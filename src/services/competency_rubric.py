"""Role level rubric focused on observable, non-technical work behaviours."""

LEVEL_RUBRIC = {
    "intern": {
        "label": "Intern",
        "description": "Học nhanh, nhận việc rõ ràng và tiến bộ nhờ hướng dẫn.",
        "competencies": [
            {"key": "autonomy", "label": "Tự chủ phù hợp", "expectation": "Hoàn thành đầu việc nhỏ có hướng dẫn; chủ động báo khi chưa rõ hoặc bị vướng.", "anchors": ["phạm vi nhiệm vụ nhỏ", "báo cáo tiến độ", "xin hỗ trợ đúng lúc"]},
            {"key": "learning", "label": "Học hỏi và tiếp nhận phản hồi", "expectation": "Tiếp nhận góp ý, áp dụng vào lần làm tiếp theo và chia sẻ điều đã học.", "anchors": ["tiếp nhận phản hồi", "cải thiện sau góp ý", "học qua thực hành"]},
            {"key": "communication", "label": "Giao tiếp và phối hợp", "expectation": "Cập nhật tiến độ rõ ràng, đặt câu hỏi cụ thể và phối hợp tôn trọng với nhóm.", "anchors": ["cập nhật tiến độ", "đặt câu hỏi", "phối hợp nhóm"]},
        ],
    },
    "junior": {
        "label": "Junior",
        "description": "Tự xử lý công việc có phạm vi rõ, biết phối hợp và xin trợ giúp đúng lúc.",
        "competencies": [
            {"key": "autonomy", "label": "Tự chủ trong phạm vi rõ", "expectation": "Tự hoàn thành công việc đã được chia nhỏ; nhận diện sớm điểm chưa chắc chắn.", "anchors": ["tự hoàn thành đầu việc", "quản lý thời hạn", "báo sớm rủi ro"]},
            {"key": "ownership", "label": "Trách nhiệm với kết quả", "expectation": "Theo sát đầu việc tới khi bàn giao, kiểm tra chất lượng và chịu trách nhiệm sửa lỗi.", "anchors": ["theo sát tới bàn giao", "kiểm tra chất lượng", "khắc phục vấn đề"]},
            {"key": "communication", "label": "Giao tiếp và phối hợp", "expectation": "Trao đổi rõ với đồng đội, tiếp nhận phản hồi và phối hợp để gỡ vướng.", "anchors": ["phối hợp đồng đội", "tiếp nhận phản hồi", "làm rõ yêu cầu"]},
        ],
    },
    "middle": {
        "label": "Middle",
        "description": "Làm chủ một phần việc từ làm rõ yêu cầu đến bàn giao và cải tiến.",
        "competencies": [
            {"key": "autonomy", "label": "Tự chủ và lập kế hoạch", "expectation": "Chủ động làm rõ phạm vi, chia nhỏ công việc và quản lý cam kết của mình.", "anchors": ["làm rõ phạm vi", "lập kế hoạch", "quản lý cam kết"]},
            {"key": "problem_solving", "label": "Giải quyết vấn đề", "expectation": "Đưa ra phương án, cân nhắc đánh đổi và xử lý vấn đề có nhiều bước.", "anchors": ["đề xuất phương án", "cân nhắc đánh đổi", "giải quyết vấn đề"]},
            {"key": "ownership", "label": "Trách nhiệm với kết quả", "expectation": "Theo dõi chất lượng sau bàn giao, chủ động cảnh báo rủi ro và cải tiến cách làm.", "anchors": ["theo dõi kết quả", "cảnh báo rủi ro", "cải tiến quy trình"]},
            {"key": "collaboration", "label": "Phối hợp liên chức năng", "expectation": "Điều phối phụ thuộc với các bên liên quan và giữ thông tin công việc thông suốt.", "anchors": ["phối hợp liên nhóm", "điều phối phụ thuộc", "thống nhất cách làm"]},
        ],
    },
    "senior": {
        "label": "Senior",
        "description": "Dẫn dắt công việc phức tạp, xử lý mơ hồ và nâng năng lực của đội ngũ.",
        "competencies": [
            {"key": "autonomy", "label": "Tự chủ trong bối cảnh mơ hồ", "expectation": "Tự xác định vấn đề và hướng đi khi đầu vào chưa đầy đủ; nêu rõ giả định và rủi ro.", "anchors": ["xử lý yêu cầu mơ hồ", "xác định hướng đi", "quản lý rủi ro"]},
            {"key": "problem_solving", "label": "Phán đoán và đánh đổi", "expectation": "Đánh giá nhiều phương án, giải thích đánh đổi và quyết định dựa trên kết quả dài hạn.", "anchors": ["đánh giá phương án", "giải thích đánh đổi", "quyết định dài hạn"]},
            {"key": "ownership", "label": "Trách nhiệm về tác động", "expectation": "Chịu trách nhiệm về kết quả ở phạm vi rộng, chất lượng và tác động tới khách hàng hoặc tổ chức.", "anchors": ["chịu trách nhiệm kết quả", "tác động khách hàng", "chất lượng dài hạn"]},
            {"key": "influence", "label": "Giao tiếp và tạo đồng thuận", "expectation": "Truyền đạt quyết định rõ ràng, xử lý khác biệt và tạo đồng thuận giữa các bên liên quan.", "anchors": ["tạo đồng thuận", "thuyết phục bên liên quan", "truyền đạt quyết định"]},
            {"key": "mentoring", "label": "Phát triển người khác", "expectation": "Chia sẻ kiến thức, hướng dẫn đồng nghiệp và nâng năng lực chung của nhóm.", "anchors": ["hướng dẫn đồng nghiệp", "mentoring", "chia sẻ kiến thức"]},
        ],
    },
}


def get_level_rubric():
    return LEVEL_RUBRIC
