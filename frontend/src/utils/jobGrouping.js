export function getCampaignLabel(job, jobs = null) {
  if (jobs) {
    const siblings = jobs.filter(item => normalizeTitle(item.title) === normalizeTitle(job.title))
      .sort((a, b) => (Date.parse(a.created_at) || 0) - (Date.parse(b.created_at) || 0) || String(a.id).localeCompare(String(b.id)));
    const index = siblings.findIndex(item => item.id === job.id);
    return siblings.length > 1 && index >= 0 ? `${job.title} ${index + 1}` : job.title;
  }
  if (Number.isInteger(job.campaign_number) && job.campaign_number > 0) {
    return `${job.title} ${job.campaign_number}`;
  }
  // Never show raw UUID or slice hash on the UI
  return job.title || '';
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

  // Count groups per normalized title so distinct roles are numbered independently
  const groupsByTitle = new Map();
  for (const g of groups) {
    const t = normalizeTitle(g.title);
    if (!groupsByTitle.has(t)) groupsByTitle.set(t, []);
    groupsByTitle.get(t).push(g);
  }

  return groups.map(g => {
    const t = normalizeTitle(g.title);
    const siblings = groupsByTitle.get(t) || [];
    const hasMultipleForTitle = siblings.length > 1;

    let campaignNumber = null;
    if (hasMultipleForTitle) {
      campaignNumber = siblings.indexOf(g) + 1;
    }

    const label = hasMultipleForTitle && campaignNumber
      ? `${g.title} ${campaignNumber}`
      : g.title;

    return { ...g, campaignNumber, label };
  });
}
