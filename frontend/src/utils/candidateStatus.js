// Keep historical database values readable under the current three-state workflow.
export function candidateStatus(status) {
  if (status === 'REVIEW') return 'PENDING';
  if (status === 'HIRED') return 'SHORTLIST';
  if (status === 'WITHDRAWN') return 'REJECT';
  return status;
}

export const candidateStatusLabels = {
  PENDING: 'Chờ xem xét',
  SHORTLIST: 'Đã duyệt',
  REJECT: 'Đã loại',
};

// Upload/processing may succeed even when the CV is blocked from scoring.
export function resumeValidity(candidate) {
  const injection = candidate.security_status === 'INJECTION'
    || candidate.security?.status === 'INJECTION'
    || candidate.cv_error_code === 'INJECTION'
    || candidate.match_tier === 'INJECTION'
    || candidate.candidate_name?.endsWith(' (INJECTION)');
  if (injection) return { tone: 'red', label: 'Chưa hợp lệ/có dấu hiệu Injection' };
  if (candidate.cv_processing_status === 'FAILED') return { tone: 'red', label: 'Không hợp lệ' };
  if (candidate.fit_score == null) return { tone: 'amber', label: 'Chờ quét' };
  return { tone: 'green', label: 'Hợp lệ' };
}
