const STOP_WORDS = new Set([
  'cho', 'voi', 'cua', 'cac', 'mot', 'trong', 'duoc', 'theo', 'lien', 'quan',
  'kinh', 'nghiem', 'ky', 'nang', 'yeu', 'cau', 'can', 'co', 'va', 've', 'tu',
  'tren', 'duoi', 'ung', 'vien', 'cong', 'viec', 'phu', 'hop', 'thuc', 'hien',
]);

function foldChar(char) {
  return char.toLocaleLowerCase('vi').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd');
}

// Keep a map back to the original UTF-16 offsets so accents and whitespace
// normalization never change the text shown to the recruiter.
function foldWithOffsets(text) {
  let folded = '';
  const starts = [];
  const ends = [];
  for (let offset = 0; offset < text.length;) {
    const char = String.fromCodePoint(text.codePointAt(offset));
    const next = offset + char.length;
    const normalized = /\s/u.test(char) ? ' ' : foldChar(char);
    if (normalized === ' ' && folded.endsWith(' ')) {
      ends[ends.length - 1] = next;
    } else {
      for (const unit of normalized) {
        folded += unit;
        starts.push(offset);
        ends.push(next);
      }
    }
    offset = next;
  }
  return { folded, starts, ends };
}

function normalizedPhrase(value) {
  return [...foldWithOffsets(String(value || '').trim()).folded].join('').trim();
}

export function findPhraseRanges(text, phrase, limit = 24) {
  if (!text || !phrase) return [];
  const source = foldWithOffsets(text);
  const target = normalizedPhrase(phrase);
  if (!target) return [];
  const singleWord = /^[a-z0-9]+$/u.test(target);
  const ranges = [];
  let from = 0;
  while (ranges.length < limit) {
    const index = source.folded.indexOf(target, from);
    if (index < 0) break;
    if (singleWord && ((index > 0 && /[a-z0-9]/u.test(source.folded[index - 1])) || /[a-z0-9]/u.test(source.folded[index + target.length] || ''))) {
      from = index + target.length;
      continue;
    }
    ranges.push({ start: source.starts[index], end: source.ends[index + target.length - 1] });
    from = index + target.length;
  }
  return ranges;
}

function distinctiveWords(value) {
  return [...new Set(normalizedPhrase(value).match(/[a-z0-9]{3,}/g) || [])]
    .filter(word => !STOP_WORDS.has(word))
    .sort((a, b) => b.length - a.length);
}

function contentLines(text) {
  let offset = 0;
  return text.split('\n').map(value => {
    const line = { value, start: offset, end: offset + value.length };
    offset = line.end + 1;
    return line;
  }).filter(line => line.value.trim());
}

function wordMatches(value, words) {
  return words.filter(word => findPhraseRanges(value, word, 1).length > 0).length;
}

function jdGroup(label) {
  const normalized = normalizedPhrase(label);
  if (/^(?:ky nang bat buoc|ky nang ho tro|ky nang uu tien)/u.test(normalized)) return 'skills';
  if (/^kinh nghiem lien quan/u.test(normalized)) return 'experience';
  if (/^hoc van/u.test(normalized)) return 'education';
  return null;
}

const JD_GROUP_CUES = {
  skills: /\b(?:ky nang|skills?|cong nghe|chuyen mon|lap trinh|frameworks?|yeu cau ky thuat)\b/u,
  experience: /\b(?:kinh nghiem|experience|nam|years?)\b/u,
  education: /\b(?:hoc van|bang cap|tot nghiep|dai hoc|cu nhan|education|degrees?)\b/u,
};

function bestJDGroupLine(text, quote, group, requirements = []) {
  const lines = contentLines(text);
  const quoteWords = distinctiveWords(quote);
  const requirementWords = distinctiveWords(requirements.join(' '));
  const cue = JD_GROUP_CUES[group];
  const ranked = lines.map((line, index) => {
    const normalized = normalizedPhrase(line.value);
    const hits = wordMatches(line.value, quoteWords);
    const requirementHits = wordMatches(line.value, requirementWords);
    const hasCue = cue.test(normalized);
    const nearbyCue = lines.slice(Math.max(0, index - 3), index).some(previous => cue.test(normalizedPhrase(previous.value)));
    const substantive = normalized.length >= 24 && !/^\d+(?:\.\d+)*\s*[.:]?$/.test(normalized);
    // Prefer the persisted skill-assessment relation. Group cues only support
    // legacy results where no CV-evidence -> JD-requirement link is available.
    const eligible = substantive && (requirementWords.length
      ? requirementHits > 0
      : hits >= 2 || (hits >= 1 && (hasCue || nearbyCue)) || hasCue);
    const score = requirementHits * 20 + hits * 5 + (hasCue ? 6 : 0) + (nearbyCue ? 2 : 0)
      + (/\b(?:yeu cau|toi thieu|thanh thao|tot nghiep|bat buoc)\b/u.test(normalized) ? 2 : 0);
    return { line, eligible, score };
  }).filter(item => item.eligible);
  ranked.sort((a, b) => b.score - a.score || a.line.start - b.line.start);
  const match = ranked[0]?.line;
  return match ? [{ start: match.start, end: match.end }] : [];
}

function bestLine(text, label, quote, side, requirements = []) {
  const lines = contentLines(text);
  if (!lines.length) return [];

  if (side === 'cv') {
    if (!quote) return [];
    const exact = findPhraseRanges(text, quote, 1)[0];
    if (exact) {
      const line = lines.reduce((best, current) => {
        const overlap = Math.max(0, Math.min(current.end, exact.end) - Math.max(current.start, exact.start));
        return overlap > best.overlap ? { line: current, overlap } : best;
      }, { line: null, overlap: 0 }).line;
      if (line) return [{ start: line.start, end: line.end }];
    }
    return [];
  }

  const group = jdGroup(label);
  if (group) return bestJDGroupLine(text, quote, group, requirements);

  const labelWords = distinctiveWords(label);
  const quoteWords = distinctiveWords(quote);
  const ranked = lines.map(line => {
    const exactLabel = label && findPhraseRanges(line.value, label, 1).length > 0;
    const labelHits = wordMatches(line.value, labelWords);
    const quoteHits = wordMatches(line.value, quoteWords);
    // A heading with only the label is weaker than a sentence that also
    // contains concrete terms from the cited CV evidence.
    const requirementLine = side === 'jd' && /(?:^|\s|:)(?:yêu cầu|tốt nghiệp|ít nhất|tối thiểu|thành thạo|có kinh nghiệm)(?:\s|:)/iu.test(line.value);
    const score = (exactLabel ? 3 : 0) + labelHits * 2 + (side === 'cv' ? quoteHits * 4 : 0)
      + (requirementLine ? 4 : 0)
      + (line.value.trim().length >= 30 ? 1 : 0);
    return { line, score, labelHits, quoteHits, exactLabel };
  }).filter(item => {
    const labelSupported = labelWords.length > 0 && item.labelHits >= Math.min(2, labelWords.length);
    const quoteSupported = quoteWords.length > 0 && item.quoteHits >= Math.min(2, quoteWords.length);
    return side === 'jd' ? item.exactLabel || labelSupported : quoteSupported || labelSupported;
  });
  ranked.sort((a, b) => b.score - a.score || a.line.start - b.line.start);
  const match = ranked[0]?.line;
  return match ? [{ start: match.start, end: match.end }] : [];
}

export function getEvidenceHighlights(jdText, cvText, criterion) {
  if (!criterion) return { jd: [], cv: [] };
  const label = String(criterion.label || '');
  const quote = String(criterion.quote || '').replace(/^[“"']|[”"']$/g, '');
  const requirements = Array.isArray(criterion.requirements)
    ? criterion.requirements.map(String).filter(Boolean)
    : criterion.requirement ? [String(criterion.requirement)] : [];
  return {
    jd: bestLine(jdText, label, quote, 'jd', requirements),
    cv: bestLine(cvText, label, quote, 'cv'),
  };
}
