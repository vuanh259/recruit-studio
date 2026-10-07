export function getCampaignLabel(job) {
  return Number.isInteger(job.campaign_number) && job.campaign_number > 0
    ? `${job.title} ${job.campaign_number}`
    : `${job.title} · ${job.id.slice(0, 8)}`;
}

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
  return Boolean(bodyA && bodyB && bodyA === bodyB);
}

export function groupJobsByOriginalJd(jobs) {
  const groups = [];
  // Stable representatives and numbering, independent of API response order.
  const orderedJobs = [...jobs].sort((a, b) => {
    const timeA = Date.parse(a.created_at) || 0;
    const timeB = Date.parse(b.created_at) || 0;
    return timeA - timeB || String(a.id).localeCompare(String(b.id));
  });
  for (const j of orderedJobs) {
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

  return groups.map(g => {
    const numbers = g.jobs.map(job => job.campaign_number).filter(number => Number.isInteger(number) && number > 0);
    const campaignNumber = numbers.length ? Math.min(...numbers) : null;
    // A permanent number comes from the DB; never recreate it from visible rows.
    const label = getCampaignLabel({ title: g.title, id: g.id, campaign_number: campaignNumber });
    return { ...g, campaignNumber, label };
  });
}
