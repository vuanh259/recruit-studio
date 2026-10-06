export function getSenderKey(candidate) {
  return candidate.forwarded_by_user_id || candidate.sender_email || candidate.sender_name || '';
}

function senderLabel(candidate) {
  return candidate.sender_name
    ? `${candidate.sender_name}${candidate.sender_email ? ` (${candidate.sender_email})` : ''}`
    : candidate.sender_email || candidate.forwarded_by_user_id;
}

export function getSenderOptions(campaignCandidates, allCandidates, selected) {
  const senders = new Map();
  for (const candidate of campaignCandidates) {
    const key = getSenderKey(candidate);
    if (key) senders.set(key, { value: key, label: senderLabel(candidate) });
  }
  if (selected && selected !== 'all' && !senders.has(selected)) {
    const candidate = allCandidates.find(row => getSenderKey(row) === selected);
    senders.set(selected, {
      value: selected,
      label: `${candidate ? senderLabel(candidate) : selected} (không có hồ sơ trong đợt này)`,
    });
  }
  return [{ value: 'all', label: 'Tất cả người gửi' }, ...senders.values()];
}
