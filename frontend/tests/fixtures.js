import { vi } from 'vitest';

/** Return a synthetic job; never contains real candidate data. */
export function makeJob(overrides = {}) {
  return { id: 'job-1', title: 'AI Engineer', body: 'Build Python APIs and RAG systems.',
    department: 'Engineering', status: 'OPEN', hiring_manager: 'Manager', hiring_manager_id: 'hm-1',
    hiring_manager_name: 'Manager', hiring_manager_email: 'manager@example.test',
    weights: { required_skills: 0.4, relevant_experience: 0.25, education: 0.1, preferred_projects: 0.1, certifications: 0.15 },
    total_applications: 3, pending_count: 1, approved_count: 1, ...overrides };
}

/** Return a synthetic application exercising screening and interview views. */
export function makeCandidate(overrides = {}) {
  return { application_id: 'app-1', resume_id: 'resume-1', candidate_name: 'Test Candidate',
    candidate_email: 'candidate@example.test', job_id: 'job-1', job_title: 'AI Engineer', fit_score: 92,
    recruiter_status: 'SHORTLIST', cv_processing_status: 'COMPLETED', security_status: 'SAFE',
    applied_at: '2026-10-18T00:00:00Z', ...overrides };
}

/** Return the UI workspace boundary, with observable offline service doubles. */
export function makeWorkspace(overrides = {}) {
  const job = makeJob();
  const methods = ['selectJob', 'notify', 'refresh', 'setSettingsOpen', 'saveJob', 'uploadJob',
    'changeJobStatus', 'deleteJob', 'analyze', 'confirmCriteria', 'decision', 'review',
    'uploadResume', 'screen', 'attachResume', 'detachCandidate', 'updateInterviewScore',
    'forwardApplication', 'rescreenCandidate', 'readManagerFeedback', 'setSenderFilter'];
  return { connected: true, jobs: [job], job, candidates: [makeCandidate()], revision: 0,
    jobGroups: [{ id: job.id, label: job.title, jobIds: [job.id] }], rescreeningIds: [],
    senderFilter: 'all', senderOptions: [{ value: 'all', label: 'Tất cả người gửi' }],
    loadCriteria: vi.fn().mockResolvedValue({ confirmed: true, criteria: {} }),
    detail: vi.fn().mockResolvedValue({ criteria: [] }),
    ...Object.fromEntries(methods.map(name => [name, vi.fn().mockResolvedValue({})])), ...overrides };
}

/** Return matched and unknown evidence without asserting real hiring suitability. */
export function makeDetail(overrides = {}) {
  return { ...makeCandidate(), fit_score: 92, adjusted_score: 86, score_maximum: 96, score_status: 'preliminary',
    recommendation: 'INTERVIEW', review_policy: 'weighted-contribution', seniority_level: 'senior',
    jd_text: 'Python APIs\n3 years AI Engineer', cv_text: 'Built Python APIs\nAI Engineer with 4 years',
    candidate: { full_name: 'Test Candidate', email: 'candidate@example.test' },
    strengths: ['Python delivery'], gaps: ['Verify ownership'], overall_narrative: 'Evidence supports review.',
    weights: { skills: 0.5, experience: 0.3, education: 0.2 },
    skills: [{ requirement: 'Python', candidate_skill: 'Python', matched: true }],
    criteria: [{ key: 'required_skills', label: 'Kỹ năng bắt buộc', state: 'match', score: 100, weight: 0.5,
      explanation: 'Python is supported.', evidence: [{ quote: 'Built Python APIs', locator: 'work_experience', page: 1 }] },
    { key: 'relevant_experience', label: 'Kinh nghiệm liên quan', state: 'unknown', score: 0, weight: 0.3,
      explanation: 'Vai trò CV nêu: Backend Engineer. JD yêu cầu vai trò: AI Engineer.' },
    { key: 'education', label: 'Học vấn', state: 'warn', score: 70, weight: 0.2, explanation: 'Verify degree.' }],
    ...overrides };
}
