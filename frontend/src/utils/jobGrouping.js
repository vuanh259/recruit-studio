export function normalizeJdBody(text) {
  if (!text) return '';
  return text.trim().toLowerCase().replace(/\r\n/g, '\n').replace(/\s+/g, ' ');
}

export function normalizeTitle(title) {
  return (title || '').trim().toLowerCase().replace(/\s+/g, ' ');
}

export function isSameOriginalJd(jobA, jobB) {
  if (!jobA || !jobB) return false;
  if (jobA.id === jobB.id) return true;
  if (jobA.jd_id && jobB.jd_id && jobA.jd_id === jobB.jd_id) return true;
  const titleA = normalizeTitle(jobA.title);
  const titleB = normalizeTitle(jobB.title);
  if (titleA !== titleB) return false;
  const bodyA = normalizeJdBody(jobA.body);
  const bodyB = normalizeJdBody(jobB.body);
  if (bodyA && bodyB) {
    return bodyA === bodyB;
  }
  return bodyA === bodyB;
}

export function groupJobsByOriginalJd(jobs) {
  const groups = [];
  for (const j of jobs) {
    const existing = groups.find(g => isSameOriginalJd(g.primaryJob, j));
    if (existing) {
      existing.jobIds.push(j.id);
      existing.jobs.push(j);
      const sender = j.recruiter_name || j.recruiter_email;
      if (sender && !existing.senders.includes(sender)) {
        existing.senders.push(sender);
      }
    } else {
      const sender = j.recruiter_name || j.recruiter_email;
      groups.push({
        id: j.id,
        primaryJob: j,
        title: j.title,
        jobIds: [j.id],
        jobs: [j],
        senders: sender ? [sender] : [],
      });
    }
  }

  const titleCounts = {};
  for (const g of groups) {
    const norm = normalizeTitle(g.title);
    titleCounts[norm] = (titleCounts[norm] || 0) + 1;
  }

  return groups.map(g => {
    const norm = normalizeTitle(g.title);
    const hasDuplicateTitle = titleCounts[norm] > 1;
    let label = g.title;
    if (hasDuplicateTitle) {
      const senderText = g.senders.length ? g.senders.join(', ') : 'Khác JD gốc';
      label = `${g.title} (JD từ ${senderText})`;
    } else if (g.senders.length > 1) {
      label = `${g.title} (${g.senders.join(', ')})`;
    }
    return { ...g, label };
  });
}
