"""Train only on group-isolated KatFish records; export the actual integer model."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from fontTools.ttLib import TTFont
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, roc_curve
from sklearn.model_selection import GroupShuffleSplit

from common import BASE_FONT, DATASET, MAX_CHARS, ROOT, WHITESPACE, integer_score, preprocess, write_json

SEED = 42
FEATURE_COUNT = 8000


def load_records(dataset=DATASET):
    records = []
    for genre, field in [('abstract', 'title'), ('essay', 'topic'), ('poetry', 'poet_number')]:
        for line_no, line in enumerate((dataset / f'{genre}.jsonl').read_text().splitlines()):
            row = json.loads(line)
            records.append(dict(id=f'{genre}:{line_no}', genre=genre, text=row['text'],
                                label=int(row['label']), group=f'{genre}:{row[field]}'))
    return records


def split_records(records):
    """Reserve ~20% of groups per genre (60/300 groups exactly in this release)."""
    train, valid = [], []
    for genre in ('abstract', 'essay', 'poetry'):
        indices = np.array([i for i, r in enumerate(records) if r['genre'] == genre])
        groups = np.array([records[i]['group'] for i in indices])
        splitter = GroupShuffleSplit(n_splits=1, test_size=max(1, round(len(set(groups)) * .2)),
                                    random_state=SEED)
        a, b = next(splitter.split(indices, groups=groups))
        train.extend(indices[a].tolist())
        valid.extend(indices[b].tolist())
    assert not {records[i]['group'] for i in train} & {records[i]['group'] for i in valid}
    return np.array(train), np.array(valid)


def vectorizer(vocabulary=None):
    return CountVectorizer(analyzer='char', ngram_range=(2, 4), lowercase=False,
                           min_df=2 if vocabulary is None else 1,
                           vocabulary=vocabulary, dtype=np.float64)


def normalize(matrix, texts):
    return matrix.multiply(1 / np.array([len(t) for t in texts])[:, None]).tocsr()


def fit(matrix, labels, c):
    return LogisticRegression(alpha=1/c, class_weight='balanced', max_iter=1500,
                              solver='lbfgs', random_state=SEED).fit(matrix, labels)


def metrics(labels, scores, threshold):
    pred = scores >= threshold
    positive, negative = labels == 1, labels == 0
    fpr, tpr, thresholds = roc_curve(labels, scores, drop_intermediate=False)
    safe = np.where(fpr <= .05)[0]
    best = safe[np.argmax(tpr[safe])]
    return dict(n=len(labels), human=int(negative.sum()), ai=int(positive.sum()),
                auroc=float(roc_auc_score(labels, scores)),
                accuracy=float(np.mean(pred == labels)),
                tpr=float(pred[positive].mean()), fpr=float(pred[negative].mean()),
                tpr_at_fpr_le_05=float(tpr[best]), achieved_fpr_le_05=float(fpr[best]),
                threshold_at_fpr_le_05=float(thresholds[best]) if np.isfinite(thresholds[best]) else None)


def train(dataset=DATASET):
    with TTFont(BASE_FONT) as base:
        cmap = base.getBestCmap()
    records = load_records(dataset)
    texts = [preprocess(r['text'], cmap) for r in records]
    labels = np.array([r['label'] for r in records])
    tr, va = split_records(records)
    train_texts = [texts[i] for i in tr]
    train_groups = [records[i]['group'] for i in tr]
    inner_a, inner_b = next(GroupShuffleSplit(n_splits=1, test_size=.2, random_state=17)
                           .split(tr, groups=train_groups))
    inner_texts = [train_texts[i] for i in inner_a]
    vec = vectorizer()
    xa = normalize(vec.fit_transform(inner_texts), inner_texts)
    inner_valid = [train_texts[i] for i in inner_b]
    xb = normalize(vec.transform(inner_valid), inner_valid)
    choices = []
    for c in (10, 100, 1000):
        clf = fit(xa, labels[tr[inner_a]], c)
        auc = roc_auc_score(labels[tr[inner_b]], clf.decision_function(xb))
        choices.append((float(auc), c))
        print(f'Inner group validation: C={c}, AUROC={auc:.4f}', flush=True)
    c = max(choices)[1]
    vec = vectorizer()
    x = normalize(vec.fit_transform(train_texts), train_texts)
    full = fit(x, labels[tr], c)
    names = vec.get_feature_names_out()
    # Only shape-stable NFC Hangul, ASCII, and common Korean punctuation enter the model.
    # All other cmap characters remain in preprocessing and in the length denominator.
    safe_chars = set(' \"\'(),.!?:;/%+-_') | set('0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz')
    safe_chars.update(chr(i) for i in range(0xAC00, 0xD7A4))
    safe_chars.update('·…“”‘’〈〉《》「」『』')
    eligible = [i for i in np.argsort(-np.abs(full.coef_[0])) if set(names[i]) <= safe_chars]
    features = sorted(names[i] for i in eligible[:FEATURE_COUNT])
    pruned = vectorizer(features)
    xp = normalize(pruned.fit_transform(train_texts), train_texts)
    clf = fit(xp, labels[tr], c)
    scale = 180 / np.max(np.abs(clf.coef_[0]))
    quantized = np.rint(clf.coef_[0] * scale).astype(int)
    weights = {g: int(w) for g, w in zip(features, quantized) if w}
    valid_texts = [texts[i] for i in va]
    scores = np.array([integer_score(t, weights) / len(t) for t in valid_texts])
    fpr, tpr, thresholds = roc_curve(labels[va], scores)
    threshold = float(thresholds[np.argmax(tpr - fpr)])
    assert np.isfinite(threshold)
    score_scale = max(float(np.std(scores)), .01)
    model = dict(version=1, feature_tag='ss17', weights=weights, threshold=threshold,
                 gauge_scale=score_scale, quantization_scale=float(scale), seed=SEED,
                 normalization=dict(max_chars=MAX_CHARS, whitespace=WHITESPACE,
                                    ascii_digits_to='0', filter='base font cmap',
                                    order=['collapse_whitespace_and_strip', 'ascii_digits_to_0',
                                           'filter_cmap', 'truncate_codepoints', 'pad_one_space_each_side'],
                                    denominator='preprocessed codepoint count INCLUDING both padding spaces',
                                    score='sum(count(ngram) * integer_weight) / char_len'),
                 classifier=dict(type='LogisticRegression', C=c, class_weight='balanced',
                                 ngram_range=[2, 4], counts='raw / preprocessed char_len',
                                 feature_budget=FEATURE_COUNT, intercept_in_threshold=True))
    genre_results = {}
    for genre in ('abstract', 'essay', 'poetry'):
        mask = np.array([records[i]['genre'] == genre for i in va])
        genre_results[genre] = metrics(labels[va][mask], scores[mask], threshold)
    report = dict(dataset='KatFish (ACL 2025)', seed=SEED, threshold=threshold,
                  overall=metrics(labels[va], scores, threshold), per_genre=genre_results,
                  features=len(weights), inner_group_validation=[dict(auroc=a, C=c) for a, c in choices],
                  split=dict(train_documents=len(tr), validation_documents=len(va),
                             train_groups=len({records[i]['group'] for i in tr}),
                             validation_groups=len({records[i]['group'] for i in va}),
                             group_overlap=0, group_fields=dict(abstract='title', essay='topic (all grades together)', poetry='poet_number'),
                             validation_ids=[records[i]['id'] for i in va],
                             train_ids=[records[i]['id'] for i in tr]),
                  notes=['Feature selection, fitting and C selection use training groups only.',
                         'Threshold chosen by maximum Youden J on validation. This is calibration-set performance, not an untouched final test.',
                         'TPR at <=5% FPR is an empirical ROC operating point, separately computed in each row.',
                         'Only 11 essay topics exist; 2 are held out. Group fractions take precedence over exact document fractions.',
                         'Scores are linguistic signals, not calibrated AI authorship probabilities. English/domain transfer is unvalidated.'],
                  dataset_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in dataset.glob('*.jsonl')})
    write_json(ROOT / 'data/scorer_model.json', model)
    write_json(ROOT / 'data/scorer_metrics.json', report)
    print(json.dumps({k: report[k] for k in ('features', 'overall', 'per_genre')}, indent=2), flush=True)
    return model


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--dataset', type=Path, default=DATASET)
    train(parser.parse_args().dataset)
