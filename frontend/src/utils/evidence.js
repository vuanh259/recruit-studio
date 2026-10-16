const STOP_WORDS = new Set([
  'cho', 'voi', 'cua', 'cac', 'mot', 'trong', 'duoc', 'theo', 'lien', 'quan',
  'kinh', 'nghiem', 'ky', 'nang', 'yeu', 'cau', 'can', 'co', 'va', 've', 'tu',
  'tren', 'duoi', 'ung', 'vien', 'cong', 'viec', 'phu', 'hop', 'thuc', 'hien',
]);

export function isExperienceCriterion(criterion) {
  return criterion?.key === 'relevant_experience'
    || String(criterion?.category ?? '').toUpperCase() === 'EXPERIENCE';
}

export function experienceExplanationLines(text) {
  const formatted = String(text ?? '')
    .replace(/[ \t]+(?=Vai trò CV nêu: |JD yêu cầu (?:vai trò|lĩnh vực): )/g, '\n')
    .replace(/\.[ \t]+(?=Có mục công việc khớp phạm vi đối chiếu|Chưa có bằng chứng công việc xác nhận phạm vi chuyên môn này|Có bằng chứng khớp một phần, nhưng chưa có mục công việc)/g, '.\n');
  return formatted.split(/\r?\n/).map(line => {
    const match = /^(Vai trò CV nêu: |JD yêu cầu (?:vai trò|lĩnh vực): )(.+)$/.exec(line);
    return { label: match?.[1] || '', value: match?.[2] ?? line, bold: Boolean(match) };
  });
}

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

// The field label before a colon tells which JD section a line belongs to, so
// "Chuyên ngành: Công nghệ thông tin" never answers an experience criterion.
const LABEL_GROUPS = [
  ['education', /^(?:hoc van|trinh do|chuyen nganh|bang cap|tot nghiep|education|degree)/u],
  ['skills', /^(?:ky nang|skills?)/u],
  ['credentials', /^(?:chung chi|ngoai ngu|certif|language)/u],
  ['experience', /^(?:kinh nghiem|so nam|nam kinh nghiem|experience|years?)/u],
];

function labelGroupOf(value) {
  const match = String(value).match(/^\s*([^:\n]{2,60}):/u);
  if (!match) return null;
  const key = normalizedPhrase(match[1]);
  return LABEL_GROUPS.find(([, pattern]) => pattern.test(key))?.[0] ?? null;
}

const JD_GROUP_CUES = {
  skills: /\b(?:ky nang|skills?|cong nghe|chuyen mon|lap trinh|frameworks?|yeu cau ky thuat)\b/u,
  experience: /\b(?:kinh nghiem|experience|nam|years?)\b/u,
  education: /\b(?:hoc van|bang cap|tot nghiep|dai hoc|cu nhan|education|degrees?)\b/u,
};

function isHeadingLine(value) {
  const trimmed = value.trim();
  return trimmed.endsWith(':') && trimmed.length <= 60;
}

// Return the content line for a matched heading, so a highlight covers the requirement itself.
function contentLineFor(lines, line) {
  if (!isHeadingLine(line.value)) return line;
  const index = lines.indexOf(line);
  return lines[index + 1] || line;
}

// Education is written as a short block (degree, school, grade). A line that
// names a degree or school pulls in the following lines that continue it.
const EDUCATION_BLOCK_CUE = /\b(?:dai hoc|cu nhan|thac si|ky su|tot nghiep|gpa|truong|hoc vien|cao dang|bang|chuyen nganh|university|college|degree|bachelor|master)\b/u;

function isUpperHeading(value) {
  const trimmed = value.trim();
  return trimmed.length >= 6 && /\p{L}/u.test(trimmed) && trimmed === trimmed.toLocaleUpperCase('vi');
}

function continuesEducation(line) {
  const value = line.value;
  return !isHeadingLine(value) && !isUpperHeading(value) && EDUCATION_BLOCK_CUE.test(normalizedPhrase(value));
}

function educationBlock(lines, index) {
  let first = index;
  while (first > 0 && index - first < 2 && continuesEducation(lines[first - 1])) first -= 1;
  const block = lines.slice(first, index + 1);
  for (let next = index + 1; next < lines.length && next <= index + 3 && continuesEducation(lines[next]); next += 1) {
    block.push(lines[next]);
  }
  return block;
}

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
    const owner = labelGroupOf(line.value);
    const sameSection = !owner || owner === group;
    // Prefer the persisted skill-assessment relation. Group cues only support
    // legacy results where no CV-evidence -> JD-requirement link is available.
    const eligible = sameSection && substantive && (requirementWords.length
      ? requirementHits > 0
      : hits >= 2 || (hits >= 1 && (hasCue || nearbyCue)) || hasCue);
    // For experience, the requirement itself is the years line or the role list, not a description.
    const requirementLine = group === 'experience' && /\b(?:so nam|nam kinh nghiem|vai tro|linh vuc)\b/u.test(normalized);
    const score = requirementHits * 20 + hits * 5 + (hasCue ? 6 : 0) + (nearbyCue ? 2 : 0)
      + (requirementLine ? 8 : 0)
      + (/\b(?:yeu cau|toi thieu|thanh thao|tot nghiep|bat buoc)\b/u.test(normalized) ? 2 : 0);
    return { line, eligible, score };
  }).filter(item => item.eligible);
  ranked.sort((a, b) => b.score - a.score || a.line.start - b.line.start);
  const match = ranked[0]?.line ? contentLineFor(lines, ranked[0].line) : null;
  if (!match) return [];
  const block = group === 'education' ? educationBlock(lines, lines.indexOf(match)) : [match];
  return block.map(line => ({ start: line.start, end: line.end }));
}

function bestLine(text, label, quote, side, requirements = []) {
  const lines = contentLines(text);
  if (!lines.length) return [];

  if (side === 'cv') {
    if (!quote) return [];
    const exact = findPhraseRanges(text, quote, 1)[0];
    if (!exact) return [];
    // A quote can wrap across hard line breaks in extracted CVs; every line it touches is evidence.
    const touched = lines.map((line, index) => ({ line, index }))
      .filter(({ line }) => line.end > exact.start && line.start < exact.end);
    if (!touched.length) return [];
    const last = touched[touched.length - 1].index;
    const block = jdGroup(label) === 'education' ? educationBlock(lines, last) : touched.map(({ line }) => line);
    const extra = block.filter(line => !touched.some(item => item.line === line));
    return [...touched.map(({ line }) => line), ...extra].map(line => ({ start: line.start, end: line.end }));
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
    const score = (exactLabel ? 3 : 0) + labelHits * 2 + quoteHits * (side === 'cv' ? 4 : 3)
      + (requirementLine ? 4 : 0)
      + (line.value.trim().length >= 30 ? 1 : 0);
    return { line, score, labelHits, quoteHits, exactLabel };
  }).filter(item => {
    const labelSupported = labelWords.length > 0 && item.labelHits >= Math.min(2, labelWords.length);
    const quoteSupported = quoteWords.length > 0 && item.quoteHits >= Math.min(2, quoteWords.length);
    return side === 'jd' ? item.exactLabel || labelSupported || quoteSupported : quoteSupported || labelSupported;
  });
  ranked.sort((a, b) => b.score - a.score || a.line.start - b.line.start);
  const match = ranked[0]?.line ? contentLineFor(lines, ranked[0].line) : null;
  return match ? [{ start: match.start, end: match.end }] : [];
}

export function getEvidenceHighlights(jdText, cvText, criterion) {
  if (!criterion) return { jd: [], cv: [] };
  const label = String(criterion.label || '');
  const quote = String(criterion.quote || '').replace(/^[“"']|[”"']$/g, '');
  const requirement = criterion.requirement || '';
  const requirements = Array.isArray(criterion.requirements) ? criterion.requirements.map(String).filter(Boolean) : requirement ? [String(requirement)] : [];
  const jdPhrase = criterion.jd_quote || requirement;
  const jdMatches = findPhraseRanges(jdText, jdPhrase);
  const jdLines = contentLines(jdText);
  const exactJD = jdMatches.map(range => {
    const line = jdLines.find(item => item.start <= range.start && item.end >= range.start);
    const normalized = normalizedPhrase(line?.value || '');
    const score = /\b(?:yeu cau|bat buoc|thanh thao|toi thieu|must|required|requirements)\b/u.test(normalized) ? 2 : 0;
    return { range, score };
  }).sort((a, b) => b.score - a.score || a.range.start - b.range.start).slice(0, 1).map(item => item.range);
  const jd = exactJD.length ? exactJD : bestLine(jdText, label, quote, 'jd', requirements);
  const cvMatches = criterion.precise ? findPhraseRanges(cvText, quote) : [];
  const lineNumber = /^\d+$/.test(String(criterion.locator || '')) ? Number(criterion.locator) : null;
  const sourceLine = lineNumber ? cvText.split('\n').slice(0, lineNumber - 1).join('\n').length + (lineNumber > 1 ? 1 : 0) : null;
  const nextNewline = sourceLine !== null ? cvText.indexOf('\n', sourceLine) : -1;
  const sourceLineEnd = nextNewline < 0 ? cvText.length : nextNewline;
  const exactCV = cvMatches.length ? [cvMatches.find(range => sourceLine !== null && range.start >= sourceLine && range.start < sourceLineEnd) || cvMatches[0]] : [];
  return { jd, cv: criterion.missing ? [] : exactCV.length ? exactCV : bestLine(cvText, label, quote, 'cv') };
}
