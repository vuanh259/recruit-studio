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
