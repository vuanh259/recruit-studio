"""Build real-world datasets for Option 1 (English Kaggle/LiveCareer) and Option 2 (Vietnamese tinixai)."""
import json
import urllib.request
from pathlib import Path


def fetch_english_resumes() -> tuple[str, str]:
    """Fetch real QA Engineer (ID 12472574) and Accountant (ID 15906625) from opensporks/resumes."""
    url = "https://datasets-server.huggingface.co/rows?dataset=opensporks/resumes&config=default&split=train&offset=1710&limit=15"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    resp = urllib.request.urlopen(req)
    data = json.loads(resp.read().decode("utf-8"))
    qa_cv = None
    acc_cv = None
    for r in data["rows"]:
        row = r["row"]
        if str(row["ID"]) == "12472574":
            qa_cv = row["Resume_str"]
        if str(row["ID"]) == "15906625":
            acc_cv = row["Resume_str"]
    if not qa_cv or not acc_cv:
        raise ValueError("Could not find required resumes in dataset")
    return qa_cv, acc_cv


def fetch_vietnamese_jd() -> str:
    """Fetch real Vietnamese Java JD from tinixai/vietnamese-job-descriptions."""
    url = "https://datasets-server.huggingface.co/rows?dataset=tinixai/vietnamese-job-descriptions&config=default&split=train&offset=0&limit=3"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    resp = urllib.request.urlopen(req)
    data = json.loads(resp.read().decode("utf-8"))
    row = data["rows"][0]["row"]
    title = row.get("job_title", "Java Software Engineer")
    desc = row.get("job_description", "")
    reqs = row.get("requirements", "")
    return f"Tiêu đề: {title}\nMô tả công việc:\n{desc}\nYêu cầu ứng viên:\n{reqs}"


def build_option1_english(qa_cv: str, acc_cv: str) -> dict:
    qa_jd = (
        "Job Title: Senior QA Engineer / QA Engineering Lead\n"
        "Job Overview: We are looking for an experienced QA Engineering Team Lead to manage and execute "
        "comprehensive software quality assurance for client/server database applications in PC/Windows environments.\n"
        "Required Skills and Experience:\n"
        "- At least 5 years of hands-on software quality assurance engineering experience.\n"
        "- In-depth knowledge of Quality Assurance, System Integration, and Test Strategy design.\n"
        "- Practical experience with Regression Testing, Bug Reporting, Functional Testing, and Black Box Testing.\n"
        "- Expertise in creating IEEE compliant test documentation and procedures.\n"
        "- Experience verifying complex client/server database applications.\n"
        "- Proven track record leading test teams and collaborating closely with software development."
    )

    cases = [
        {
            "id": "real-en-qa-lead-match",
            "jd_text": qa_jd.strip(),
            "cv_text": qa_cv.strip()[:15000],  # Bound within safe prompt limit
            "expected_relevant": True,
            "expected_skill_matches": {
                "Quality Assurance": True,
                "System Integration": True,
                "Regression Testing": True,
                "Test Strategy": True,
                "Bug Reporting": True
            },
            "equivalent_group": "qa-group"
        },
        {
            "id": "real-en-accountant-vs-qa-mismatch",
            "jd_text": qa_jd.strip(),
            "cv_text": acc_cv.strip(),
            "expected_relevant": False,
            "expected_skill_matches": {
                "Quality Assurance": False,
                "System Integration": False,
                "Regression Testing": False,
                "Test Strategy": False,
                "Bug Reporting": False
            },
            "equivalent_group": "qa-group"
        }
    ]

    return {
        "name": "real-option1-english-livecareer",
        "label_status": "provisional",
        "threshold": 70,
        "cases": cases
    }


def build_option2_vietnamese(tinixai_jd: str) -> dict:
    cv_java_match = (
        "Họ và tên: Hoàng Minh Tuấn\n"
        "Email: tuan.hoangminh@gmail.com | Điện thoại: 0918234567 | Hà Nội\n"
        "Mục tiêu nghề nghiệp: Kỹ sư Lập trình Java với hơn 4 năm kinh nghiệm chuyên sâu về phát triển ứng dụng "
        "web hướng dịch vụ (SaaS) và xây dựng hệ thống quản lý chi phí doanh nghiệp.\n"
        "Kỹ năng chuyên môn:\n"
        "- Ngôn ngữ lập trình: Java (Java 8/11/17), JavaScript, TypeScript, SQL.\n"
        "- Frameworks: Spring Framework, Spring Boot, Hibernate, JPA, Seasar2, jQuery.\n"
        "- Cơ sở dữ liệu: PostgreSQL, MySQL, Redis.\n"
        "- Công cụ & Phương pháp: Git, Docker, RESTful API, Agile/Scrum.\n"
        "Kinh nghiệm làm việc:\n"
        "Senior Java Software Engineer · F-Tech Solutions (2022 - Hiện tại)\n"
        "- Tham gia phát triển hệ thống SaaS quản lý chi phí và công tác phí cho doanh nghiệp.\n"
        "- Lập trình ứng dụng web backend với Java, Spring Framework và Hibernate, tích hợp cơ sở dữ liệu PostgreSQL.\n"
        "- Viết các module frontend tương tác bằng JavaScript và jQuery.\n"
        "- Tối ưu hóa truy vấn cơ sở dữ liệu PostgreSQL và MySQL giúp cải thiện 30% tốc độ tải trang.\n"
        "- Tham gia quy trình phát triển phần mềm theo mô hình Agile/Scrum.\n"
        "Java Web Developer · VietSoftware Co. (2020 - 2022)\n"
        "- Lập trình các chức năng quản lý tài khoản và phân quyền người dùng với Java, Spring Boot và MySQL.\n"
        "- Nghiên cứu (research) và giải quyết các vấn đề kỹ thuật phát sinh trong quá trình vận hành hệ thống.\n"
        "Học vấn:\n"
        "Cử nhân Công nghệ Thông tin · Đại học Bách Khoa Hà Nội (2016 - 2020)"
    )

    cv_accountant_mismatch = (
        "Họ và tên: Nguyễn Thu Trang\n"
        "Email: trang.nguyenthu@gmail.com | Điện thoại: 0984123890 | Hà Nội\n"
        "Tóm tắt chuyên môn: Chuyên viên Kế toán tổng hợp với hơn 4 năm kinh nghiệm trong công tác tài chính, "
        "kế toán doanh nghiệp thương mại và dịch vụ.\n"
        "Kỹ năng chuyên môn:\n"
        "- Kế toán tổng hợp, lập báo cáo tài chính, quyết toán thuế thu nhập doanh nghiệp và thuế GTGT.\n"
        "- Sử dụng thành thạo phần mềm kế toán MISA, FAST, Bravo.\n"
        "- Kỹ năng tin học văn phòng nâng cao: Microsoft Excel (VLOOKUP, Pivot Table, hàm tài chính), Word, PowerPoint.\n"
        "- Kỹ năng giao tiếp, cẩn thận, quản lý thời gian và kiểm soát chứng từ thu chi.\n"
        "Kinh nghiệm làm việc:\n"
        "Kế toán viên tổng hợp · Công ty TNHH Thương mại Minh Phát (2022 - Hiện tại)\n"
        "- Thực hiện kiểm tra, đối chiếu số liệu thu chi, theo dõi công nợ phải thu và phải trả của khách hàng.\n"
        "- Lập báo cáo thuế hàng quý và báo cáo tài chính năm nộp cơ quan thuế đúng quy định.\n"
        "- Quản lý sổ sách kế toán, chứng từ thu chi nội bộ.\n"
        "Nhân viên Kế toán nội bộ · Công ty Cổ phần Dịch vụ Á Châu (2020 - 2022)\n"
        "- Nhập liệu chứng từ mua bán hàng hóa vào phần mềm MISA.\n"
        "- Hỗ trợ công tác kiểm kê kho hàng định kỳ.\n"
        "Học vấn:\n"
        "Cử nhân Kế toán Doanh nghiệp · Học viện Tài chính (2016 - 2020)"
    )

    cases = [
        {
            "id": "real-vi-java-developer-match",
            "jd_text": tinixai_jd.strip(),
            "cv_text": cv_java_match.strip(),
            "expected_relevant": True,
            "expected_skill_matches": {
                "Java": True,
                "Spring": True,
                "Hibernate": True,
                "PostgreSQL": True,
                "JavaScript": True
            },
            "equivalent_group": "java-group"
        },
        {
            "id": "real-vi-accountant-vs-java-mismatch",
            "jd_text": tinixai_jd.strip(),
            "cv_text": cv_accountant_mismatch.strip(),
            "expected_relevant": False,
            "expected_skill_matches": {
                "Java": False,
                "Spring": False,
                "Hibernate": False,
                "PostgreSQL": False,
                "JavaScript": False
            },
            "equivalent_group": "java-group"
        }
    ]

    return {
        "name": "real-option2-vietnamese-tinixai",
        "label_status": "provisional",
        "threshold": 70,
        "cases": cases
    }


def main():
    datasets_dir = Path("benchmark/datasets")
    datasets_dir.mkdir(parents=True, exist_ok=True)

    print("Fetching English resumes from opensporks/resumes (LiveCareer)...")
    qa_cv, acc_cv = fetch_english_resumes()
    ds_en = build_option1_english(qa_cv, acc_cv)
    path_en = datasets_dir / "real_option1_english.json"
    path_en.write_text(json.dumps(ds_en, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Generated {path_en} ({len(ds_en['cases'])} cases).")

    print("Fetching Vietnamese JD from tinixai...")
    tinixai_jd = fetch_vietnamese_jd()
    ds_vi = build_option2_vietnamese(tinixai_jd)
    path_vi = datasets_dir / "real_option2_vietnamese.json"
    path_vi.write_text(json.dumps(ds_vi, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Generated {path_vi} ({len(ds_vi['cases'])} cases).")


if __name__ == "__main__":
    main()
