import sys
import os
sys.path.insert(0, os.path.abspath('.'))
sys.stdout.reconfigure(encoding='utf-8')
from src.core.database import get_db
from src.services.job_service import list_jobs
from src.services.screening_service import list_applications_for_job

user_hm = {'id': '41c9f39c-c222-41c7-97c0-1f6b494eaa90', 'role': 'HIRING_MANAGER'}
user_hr = {'id': '41c9f39c-c222-41c7-97c0-1f6b494eaa90', 'role': 'RECRUITER'}

for conn in get_db():
    print('=== HM JOBS & APPLICATIONS ===')
    hm_jobs = list_jobs(conn, current_user=user_hm)
    print(f'Total HM jobs: {len(hm_jobs)}')
    for j in hm_jobs:
        print(f'  JOB: {j.id} | {j.title} | HM_ID: {j.hiring_manager_id}')
        apps = list_applications_for_job(j.id, None, None, conn, current_user=user_hm)
        print(f'    HM apps count: {len(apps)}')
        for c in apps:
            print(f'    CAND: {c.get("candidate_name")} | status: {c.get("recruiter_status")} | fwd: {c.get("forwarded_to_manager")} | to: {c.get("forwarded_to_user_id")} | by: {c.get("forwarded_by_user_id")} | mgr_dec: {c.get("manager_decision")}')
            
    print('\n=== HR JOBS & APPLICATIONS ===')
    hr_jobs = list_jobs(conn, current_user=user_hr)
    print(f'Total HR jobs: {len(hr_jobs)}')
    for j in hr_jobs:
        print(f'  JOB: {j.id} | {j.title} | HM_ID: {j.hiring_manager_id}')
        apps = list_applications_for_job(j.id, None, None, conn, current_user=user_hr)
        print(f'    HR apps count: {len(apps)}')
        for c in apps:
            print(f'    CAND: {c.get("candidate_name")} | status: {c.get("recruiter_status")} | fwd: {c.get("forwarded_to_manager")} | to: {c.get("forwarded_to_user_id")} | by: {c.get("forwarded_by_user_id")} | mgr_dec: {c.get("manager_decision")}')
