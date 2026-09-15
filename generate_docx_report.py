import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import datetime

def set_cell_background(cell, fill_hex):
    tcPr = cell._element.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill_hex)
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._element.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def create_report():
    doc = docx.Document()

    # Page setup - 1 inch margins
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)

    # Styling colors
    PRIMARY = RGBColor(30, 58, 138)     # Deep Indigo / Navy
    SECONDARY = RGBColor(16, 185, 129)  # Emerald Green
    DARK_TEXT = RGBColor(30, 41, 59)   # Slate 800
    MUTED_TEXT = RGBColor(100, 116, 139) # Slate 500

    # -------------------------------------------------------------
    # COVER / HEADER
    # -------------------------------------------------------------
    p_meta = doc.add_paragraph()
    p_meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_uni = p_meta.add_run("BÁO CÁO ĐẶC TẢ KỸ THUẬT & KIẾN TRÚC ĐỒ ÁN\n")
    r_uni.bold = True
    r_uni.font.size = Pt(13)
    r_uni.font.color.rgb = PRIMARY

    r_subj = p_meta.add_run("HỌC PHẦN: CÔNG NGHỆ PHÁT TRIỂN ỨNG DỤNG DOANH NGHIỆP\n")
    r_subj.bold = True
    r_subj.font.size = Pt(12)
    r_subj.font.color.rgb = MUTED_TEXT

    p_div = doc.add_paragraph()
    p_div.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_line = p_div.add_run("―" * 35)
    r_line.font.color.rgb = SECONDARY

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_title = p_title.add_run("HỆ THỐNG TRỢ LÝ DINH DƯỠNG CÁ NHÂN HÓA VÀ ĐÁNH GIÁ CÔNG THỨC MÓN ĂN THỜI GIAN THỰC\n(AI PERSONALIZED NUTRITION & RECIPE ASSISTANT)")
    r_title.bold = True
    r_title.font.size = Pt(17)
    r_title.font.color.rgb = PRIMARY

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_sub = p_sub.add_run("Tập trung kiến trúc Chrome Extension Manifest V3, cơ chế bóc tách công thức thời gian thực, cầu nối liên thông nền tảng Macros-Calculator và trí tuệ nhân tạo cá nhân hóa")
    r_sub.italic = True
    r_sub.font.size = Pt(10.5)
    r_sub.font.color.rgb = MUTED_TEXT

    doc.add_paragraph() # Spacing

    # Info table
    table_info = doc.add_table(rows=3, cols=2)
    table_info.alignment = WD_TABLE_ALIGNMENT.CENTER
    data_info = [
        ("Nền tảng tích hợp nguồn:", "Macros-Calculator Open Platform (Port 8001)"),
        ("Tầng xử lý AI & Middleware:", "AI-Nutrition-Assistant FastAPI (Port 8000)"),
        ("Mặt trước tương tác người dùng:", "Chrome Extension Manifest V3 (Dynamic DOM Injection)")
    ]
    for i, (k, v) in enumerate(data_info):
        row = table_info.rows[i]
        c1 = row.cells[0]
        c2 = row.cells[1]
        c1.text = k
        c2.text = v
        c1.paragraphs[0].runs[0].bold = True
        c1.paragraphs[0].runs[0].font.size = Pt(9.5)
        c2.paragraphs[0].runs[0].font.size = Pt(9.5)
        set_cell_background(c1, "F1F5F9")
        set_cell_background(c2, "F8FAFC")
        set_cell_margins(c1, 60, 60, 100, 100)
        set_cell_margins(c2, 60, 60, 100, 100)

    doc.add_page_break()

    # -------------------------------------------------------------
    # HELPER FUNCTIONS FOR SECTIONS
    # -------------------------------------------------------------
    def add_h1(text):
        h = doc.add_paragraph()
        h.paragraph_format.space_before = Pt(16)
        h.paragraph_format.space_after = Pt(6)
        r = h.add_run(text)
        r.bold = True
        r.font.size = Pt(14)
        r.font.color.rgb = PRIMARY
        return h

    def add_h2(text):
        h = doc.add_paragraph()
        h.paragraph_format.space_before = Pt(12)
        h.paragraph_format.space_after = Pt(4)
        r = h.add_run(text)
        r.bold = True
        r.font.size = Pt(12)
        r.font.color.rgb = SECONDARY
        return h

    def add_h3(text):
        h = doc.add_paragraph()
        h.paragraph_format.space_before = Pt(8)
        h.paragraph_format.space_after = Pt(2)
        r = h.add_run(text)
        r.bold = True
        r.font.size = Pt(10.5)
        r.font.color.rgb = DARK_TEXT
        return h

    def add_p(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.15
        r = p.add_run(text)
        r.font.size = Pt(10)
        r.font.color.rgb = DARK_TEXT
        return p

    def add_bullet(bold_prefix, text):
        p = doc.add_paragraph(style='List Bullet')
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.15
        r1 = p.add_run(bold_prefix + ": ")
        r1.bold = True
        r1.font.size = Pt(10)
        r1.font.color.rgb = DARK_TEXT
        r2 = p.add_run(text)
        r2.font.size = Pt(10)
        r2.font.color.rgb = DARK_TEXT
        return p

    def add_callout(title, text):
        tbl = doc.add_table(rows=1, cols=1)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = tbl.cell(0, 0)
        set_cell_background(cell, "F0FDF4") # Light green / subtle
        set_cell_margins(cell, 100, 100, 150, 150)
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(2)
        r_t = p.add_run(f"💡 {title}\n")
        r_t.bold = True
        r_t.font.size = Pt(10)
        r_t.font.color.rgb = SECONDARY
        r_b = p.add_run(text)
        r_b.font.size = Pt(9.5)
        r_b.font.color.rgb = DARK_TEXT
        doc.add_paragraph() # Space

    # -------------------------------------------------------------
    # CONTENT
    # -------------------------------------------------------------
    add_h1("CHƯƠNG 1: TỔNG QUAN DỰ ÁN VÀ BỐI CẢNH ỨNG DỤNG DOANH NGHIỆP")
    
    add_h2("1.1. Đặt vấn đề và Tính cấp thiết")
    add_p("Trong kỷ nguyên số hóa y tế và chăm sóc sức khỏe chủ động, nhu cầu ăn uống cá nhân hóa (Personalized Nutrition) của người dùng ngày càng tăng mạnh. Khi người dùng truy cập các trang công thức nấu ăn trực tuyến (như Bách Hóa XANH, Cookpad, Hướng Nghiệp Á Âu...), họ gặp phải rào cản rất lớn: các bài viết chỉ mô tả cách nấu chung chung mà không cho biết món ăn đó có phù hợp với chỉ số thể trạng (chiều cao, cân nặng, độ tuổi), mức độ vận động và mục tiêu dinh dưỡng cá nhân (giảm cân, tăng cơ, duy trì) của họ hay không.")
    add_p("Đồng thời, đối với bài toán Công nghệ phát triển ứng dụng doanh nghiệp, việc xây dựng lại toàn bộ hệ thống quản trị thể trạng từ con số 0 là không tối ưu. Thay vào đó, mô hình kiến trúc hiện đại ưu tiên việc liên kết, mở rộng và tích hợp các nền tảng nguồn mở (Open-Source Platforms) sẵn có, đóng vai trò như một cầu nối trung gian (Middleware) đem lại giá trị gia tăng tức thời cho người dùng.")

    add_h2("1.2. Mục tiêu nghiên cứu và Giải pháp")
    add_p("Dự án xây dựng một giải pháp hoàn chỉnh với 3 mục tiêu cốt lõi:")
    add_bullet("Tích hợp nền tảng nguồn mở", "Sử dụng dự án Macros-Calculator làm nhà cung cấp dữ liệu thể trạng gốc (User Profile, Nutrition Goals, BMR/TDEE).")
    add_bullet("Trợ lý tiện ích trình duyệt (Chrome Extension)", "Hoạt động trực tiếp trên trình duyệt của người dùng, tự động bóc tách thành phần nguyên liệu từ bất kỳ bài viết ẩm thực nào trên Internet trong thời gian thực.")
    add_bullet("Trí tuệ nhân tạo và tính toán dinh dưỡng chính xác", "Kết hợp thuật toán dinh dưỡng tất định (Deterministic Engine) để tính khẩu phần và chỉ số Calo/Macro, đi kèm mô hình AI giải thích và đề xuất điều chỉnh thực đơn phù hợp cho từng cá nhân.")

    add_h1("CHƯƠNG 2: KIẾN TRÚC HỆ THỐNG VÀ PHÂN ĐỊNH VAI TRÒ CÁC THÀNH PHẦN")

    add_h2("2.1. Sơ đồ kiến trúc 3 tầng (3-Tier Enterprise Architecture)")
    add_p("Hệ thống được thiết kế theo nguyên tắc phân tách trách nhiệm (Separation of Concerns) với 3 thành phần độc lập nhưng giao tiếp liền mạch:")
    
    add_bullet("Thành phần 1: Nền tảng lõi Macros-Calculator (Cổng 8001)", 
               "Đóng vai trò là Identity & Nutrition Goals Provider. Lưu trữ hồ sơ người dùng gốc (chiều cao, cân nặng, ngày sinh, mức độ vận động) và tính toán mục tiêu năng lượng nền tảng.")
    add_bullet("Thành phần 2: Tầng Trung Gian & AI Nutrition Assistant Backend (Cổng 8000)", 
               "Đóng vai trò là Integration Middleware & AI Engine. Tiếp nhận yêu cầu từ Extension, chuẩn hóa nguyên liệu tiếng Việt/quốc tế, tính toán tương thích cá nhân hóa, đồng bộ dữ liệu hai chiều (Two-Way Sync), quản lý lịch sử quét món ăn và xuất file báo cáo JSON/CSV.")
    add_bullet("Thành phần 3: Tiện ích Trình duyệt Chrome Extension (Client Frontend)", 
               "Điểm chạm trực tiếp với người dùng. Chạy trên trình duyệt, trực tiếp đọc cấu trúc bài báo ẩm thực, hiển thị bảng đồng hồ dinh dưỡng, cho phép tinh chỉnh khẩu phần và quản lý tài khoản.")

    add_callout("Giới hạn phạm vi hợp lý của nền tảng nguồn Macros-Calculator",
                "Hệ thống không can thiệp sâu làm thay đổi bản chất của Macros-Calculator. Macros-Calculator chỉ được sử dụng đúng vai trò: Nguồn dữ liệu User Profile + Nutrition Goals + Xác thực. Toàn bộ nghiệp vụ bóc tách web, phân tích thực đơn bằng AI, tính điểm tương thích cá nhân và giao diện trên trang web do Extension và Middleware đảm nhiệm hoàn toàn.")

    add_h2("2.2. Cơ chế đồng bộ dữ liệu hai chiều (Two-Way Synchronization)")
    add_p("Một thách thức kinh điển trong kiến trúc ứng dụng doanh nghiệp là sự nhất quán dữ liệu (Data Consistency) giữa tiện ích biên (Extension) và hệ thống máy chủ nền tảng (Macros-Calculator):")
    add_bullet("Chiều Kéo (Pull Sync)", "Khi người dùng mở Extension hoặc bấm 'Đồng bộ từ Macros-Calculator', hệ thống tự động kết nối qua REST API (GET /api/settings và GET /api/users/me) của cổng 8001 để kéo các chỉ số chiều cao, cân nặng, mục tiêu mới nhất về lưu trữ tại Middleware.")
    add_bullet("Chiều Đẩy (Push Sync)", "Khi người dùng cập nhật hồ sơ cá nhân ngay trên giao diện Extension (ví dụ: thay đổi cân nặng mục tiêu, tỷ lệ thay đổi cân nặng/tuần), Middleware sẽ tự động kích hoạt lệnh PUT /api/settings đẩy ngược chỉ số này sang cập nhật trong CSDL SQLite (macros.db) của Macros-Calculator. Nhờ đó, việc đồng bộ không bao giờ làm mất dữ liệu tùy chỉnh của người dùng.")

    add_h1("CHƯƠNG 3: ĐẶC TẢ CHI TIẾT TIỆN ÍCH TRÌNH DUYỆT (CHROME EXTENSION)")
    add_p("Chrome Extension là thành phần trọng tâm, là bộ mặt của đồ án, mang đến trải nghiệm trực quan và tự động hóa cao nhất cho người dùng cuối.")

    add_h2("3.1. Cấu trúc nội tại Manifest V3")
    add_p("Tiện ích được xây dựng theo chuẩn Manifest V3 hiện đại nhất của Google Chrome, đảm bảo an toàn bảo mật và hiệu năng cao:")
    add_bullet("manifest.json", "Khai báo quyền hạn tối giản: activeTab, storage, scripting và liên kết API cục bộ (host_permissions).")
    add_bullet("Background Service Worker (service_worker.js)", "Xử lý các sự kiện ngầm, quản lý vòng đời cài đặt và khởi tạo trạng thái tiện ích.")
    add_bullet("Content Script (content_script.js)", "Được tiêm (inject) vào trang web đang xem để thực hiện trích xuất cấu trúc dữ liệu món ăn.")
    add_bullet("Popup Interface (popup.html / popup.css / popup.js)", "Giao diện người dùng dạng cửa sổ nổi với phong cách Dark Mode chuyên nghiệp, sử dụng bảng màu HSL cao cấp, hiệu ứng chuyển động mượt mà và trực quan.")

    add_h2("3.2. Động cơ Bóc tách Món ăn Đa tầng (Smart Recipe DOM Extractor)")
    add_p("Khác với các tiện ích thông thường chỉ đọc được một trang web cố định, Chrome Extension của đồ án sở hữu thuật toán bóc tách đa tầng thích ứng với hầu hết các website ẩm thực Việt Nam và quốc tế:")
    
    table_ext = doc.add_table(rows=5, cols=2)
    table_ext.alignment = WD_TABLE_ALIGNMENT.CENTER
    ext_data = [
        ("Tầng 1: Chuẩn Schema JSON-LD", "Tự động tìm kiếm các thẻ <script type='application/ld+json'> định dạng chuẩn Schema.org/Recipe để lấy tên món, danh sách nguyên liệu định lượng và hướng dẫn nấu."),
        ("Tầng 2: Thuộc tính Microdata", "Quét các phần tử chứa thuộc tính [itemprop='recipeIngredient'] hoặc [itemprop='ingredients']."),
        ("Tầng 3: Điều hướng Tiêu đề Thông minh (Smart Heading Navigation)", "Được tối ưu riêng cho các trang ẩm thực Việt Nam (như Hướng Nghiệp Á Âu huongnghiepaau.com, Bách Hóa XANH, Bếp Gia Đình...). Quét các thẻ tiêu đề (h1-h6, strong) chứa từ khóa 'Nguyên liệu', 'Thành phần', 'Chuẩn bị' và tự động thu thập các thẻ danh sách ul/ol hoặc đoạn văn p chứa nguyên liệu định lượng phía sau cho đến khi gặp tiêu đề 'Cách làm'."),
        ("Tầng 4: Bộ lọc Từ vựng và Đơn vị Định lượng", "Hệ thống sử dụng biểu thức chính quy (Regex) đối soát đơn vị đo lường tiếng Việt (g, kg, ml, muỗng, thìa, tép, củ, quả, trái, lát...) kết hợp danh mục thực phẩm phổ biến để loại trừ các mẹo vặt và bài viết phi thực phẩm."),
        ("Cơ chế Nạp Script Động (Dynamic Injection)", "Nếu người dùng mở Extension trên một tab đã có sẵn từ trước, Extension tự động dùng chrome.scripting.executeScript để kích hoạt content script ngay lập tức mà không bắt buộc người dùng phải F5 lại trang web.")
    ]
    for i, (k, v) in enumerate(ext_data):
        row = table_ext.rows[i]
        c1 = row.cells[0]
        c2 = row.cells[1]
        c1.text = k
        c2.text = v
        c1.paragraphs[0].runs[0].bold = True
        c1.paragraphs[0].runs[0].font.size = Pt(9.5)
        c2.paragraphs[0].runs[0].font.size = Pt(9.5)
        set_cell_background(c1, "F8FAFC")
        set_cell_background(c2, "FFFFFF")
        set_cell_margins(c1, 50, 50, 80, 80)
        set_cell_margins(c2, 50, 50, 80, 80)

    doc.add_paragraph() # Spacing

    add_h2("3.3. Cơ chế Phát hiện và Cảnh báo Trang Phi Ẩm thực")
    add_p("Để đảm bảo tính minh bạch và chuyên nghiệp, khi người dùng mở Extension trên một trang web không phải là bài viết ẩm thực (ví dụ: Google, YouTube, Facebook, Tin tức thời sự...):")
    add_bullet("Màn hình cảnh báo chuyên nghiệp", "Extension không tải ngầm công thức mẫu gây hiểu lầm, mà lập tức hiển thị thẻ thông báo: '🔍🍽️ Không Phát Hiện Công Thức Nấu Ăn' đi kèm danh sách các trang web ẩm thực gợi ý.")
    add_bullet("Chế độ Thử nghiệm Chủ động (Demo Mode)", "Cung cấp nút bấm '🧪 Xem Món Mẫu (Demo)' để người dùng hoặc giảng viên có thể kiểm tra tính năng phân tích và giao diện của Extension bất cứ lúc nào mà không bắt buộc phải mở trang nấu ăn thật.")

    add_h2("3.4. Hệ thống Đánh giá Tương thích Cá nhân hóa (Personalized Compatibility Engine)")
    add_p("Khi bóc tách được danh sách nguyên liệu, Extension gửi yêu cầu về Middleware (POST /api/recipes/analyze). Quy trình xử lý gồm 2 bước độc lập:")
    add_bullet("Bước 1: Tính toán Tất định (Deterministic Nutrition Calculation)", 
               "Tổng hợp chính xác Calo, Protein, Carbs, Fat dựa trên bảng dữ liệu thành phần thực phẩm Việt Nam & quốc tế. Chia theo số khẩu phần và nhân với khẩu phần người dùng chọn trên Extension (+ / − 0.5 phần).")
    add_bullet("Bước 2: Chấm điểm Tương thích Thể trạng (Score 0 - 100)", 
               "So sánh tỷ lệ năng lượng của món ăn với Ngân sách Calo hàng ngày của người dùng (dựa trên mục tiêu lấy từ Macros-Calculator). Món ăn được xếp loại theo 4 cấp độ: Rất phù hợp (80-100, xanh lá), Phù hợp (65-79, xanh dương), Tạm được (50-64, vàng cam), và Ít phù hợp (<50, đỏ).")
    add_bullet("Bước 3: Lập luận và Đề xuất AI (AI Reasoning)", 
               "Mô hình AI chỉ nhận dữ liệu đã được tính toán từ Bước 1 và Bước 2 để đưa ra nhận xét giải thích: vì sao món ăn này phù hợp với thể trạng, và đề xuất điều chỉnh nguyên liệu (ví dụ: giảm dầu mỡ, tăng rau xanh, bổ sung đạm).")

    add_h2("3.5. Trải nghiệm Doanh nghiệp và Quản trị Tài khoản")
    add_bullet("Thanh Trạng Thái Cầu Nối (Bridge Bar)", 
               "Hiển thị rõ ràng tài khoản đang đăng nhập, nền tảng nguồn kết nối ('Macros Calculator Platform'), và tên miền website bài báo đang duyệt ('huongnghiepaau.com', 'bachhoaxanh.com'...).")
    add_bullet("Bộ nhớ Đa tài khoản & Chuyển đổi Nhanh", 
               "Hỗ trợ ghi nhớ danh sách các tài khoản đã đăng nhập, hiển thị dưới dạng thẻ bấm nhanh (Quick Chips: demouser, user_cut, user_bulk...). Cho phép xóa lẻ từng tài khoản bằng dấu '✕' hoặc xóa toàn bộ danh sách.")
    add_bullet("Ẩn/Hiện Mật khẩu An toàn", 
               "Nút bấm chuyển đổi trực quan (👁️ / 🙈) giúp người dùng kiểm tra mật khẩu đã nhập khi đăng nhập.")
    add_bullet("Xuất Dữ liệu Đa chuẩn (JSON & CSV)", 
               "Cung cấp tính năng tải xuống file .JSON (chuẩn RESTful để nạp vào các phần mềm quản lý bữa ăn khác) và file .CSV (chuẩn UTF-8 BOM hiển thị tiếng Việt hoàn hảo trên Microsoft Excel / Google Sheets dành cho bác sĩ dinh dưỡng hoặc lập danh sách đi chợ).")

    add_h2("3.6. ĐẶC TẢ CHI TIẾT CÁC YÊU CẦU ĐẶC THÙ TỪ GIẢNG VIÊN VỪA TRIỂN KHAI")
    add_p("Nhằm đáp ứng đầy đủ các câu hỏi vấn đáp và tiêu chí đánh giá khắt khe của Giảng viên môn học, nhóm đã tập trung hoàn thiện 3 bài toán kiến trúc cốt lõi:")

    add_h3("A. Bài toán Lưu Trữ Dữ Liệu Người Dùng (Data Persistence Architecture)")
    add_p("Giảng viên đặt câu hỏi: 'Thông tin người dùng được lưu ở đâu? Khi thay đổi tài khoản thì dữ liệu được xử lý thế nào để không bị ghi đè?'. Hệ thống đã thiết kế mô hình lưu trữ 3 tầng phân định rạch ròi:")
    add_bullet("1. CSDL Nền tảng Nguồn (Macros-Calculator)", "Lưu trữ tại tệp SQLite (macros.db) gồm bảng users và settings. Chứa thông số nhân trắc học gốc: chiều cao, cân nặng, độ tuổi, giới tính, mức vận động, mục tiêu calo/macro cơ sở.")
    add_bullet("2. CSDL Tầng Trung Gian (AI Nutrition Assistant)", "Lưu trữ tại tệp SQLite (nutrition_assistant.db) gồm bảng users, user_profiles, nutrition_profiles và user_recipe_history. Đóng vai trò mở rộng thêm các trường chuyên biệt: khẩu phần ăn, sở thích dinh dưỡng, tiền sử dị ứng, và các chỉ số BMR/TDEE tính toán.")
    add_bullet("3. Bộ nhớ Biên Trình Duyệt (Chrome Storage Local)", "Lưu trữ trên chrome.storage.local của client: mã JWT Token phiên làm việc, danh sách saved_accounts và bộ nhớ đệm cached_user_profile để tăng tốc render giao diện.")
    add_bullet("Cơ chế Cô lập Đa Tài khoản (Multi-Account Isolation)", "Khi người dùng đăng xuất (handleLogout), toàn bộ cache cục bộ của tài khoản cũ bị giải phóng hoàn toàn. Khi đăng nhập tài khoản mới, hệ thống tự động tải đúng hồ sơ của tài khoản đó. Nếu tài khoản mới chưa từng có hồ sơ, Middleware sẽ tự động khởi tạo bộ chỉ số tiêu chuẩn (Default Profile) thay vì báo lỗi 404.")

    add_h3("B. Bài toán Lưu Vết Lịch Sử Quét Bài Báo (Recipe Audit Trail & History Management)")
    add_p("Giảng viên yêu cầu: 'Cần có lịch sử lưu vết những lần sử dụng Extension của từng tài khoản để chứng minh tính ứng dụng và khả năng theo dõi tiến trình dinh dưỡng'. Hệ thống đã triển khai trọn vẹn:")
    add_bullet("Mô hình Dữ liệu Lịch sử (UserRecipeHistory)", "Mỗi lần người dùng quét một bài báo ẩm thực và bấm phân tích thành công, một bản ghi được lưu tự động với các trường: user_id (liên kết tài khoản), recipe_id (mã công thức), servings_analyzed (khẩu phần chọn), compatibility_score (điểm 0-100), compatibility_tier (xếp loại), personalized_metrics (thông số calo/macro chi tiết) và analyzed_at (thời gian quét UTC).")
    add_bullet("Ngăn Kéo Lịch Sử Trực Quan (History Drawer)", "Bấm nút '📜 Lịch sử' trên thanh Header để mở giao diện lịch sử được phân tách biệt lập theo tài khoản hiện hành. Mỗi thẻ món ăn hiển thị tên món, thời gian quét (chuẩn Việt Nam vi-VN), huy hiệu điểm số có màu sắc tương ứng (xanh lá nếu phù hợp, đỏ nếu ít phù hợp) và tóm tắt Calo/Protein/Khẩu phần.")
    add_bullet("Tính năng Chạm Để Xem Lại (One-Click Replay)", "Người dùng chỉ cần nhấp vào bất kỳ thẻ món ăn nào trong quá khứ, Extension sẽ tự động nạp lại toàn bộ biểu đồ dinh dưỡng, điểm tương thích và lời khuyên AI của món ăn đó lên màn hình chính mà không cần mở lại bài báo gốc.")
    add_bullet("Xóa Chọn Lọc và Dọn Sạch (Granular & Bulk Deletion)", "Hỗ trợ nút thùng rác 🗑️ trên từng thẻ món để xóa lẻ (DELETE /api/recipes/history/{id}) và nút '🗑️ Xóa hết' trên thanh tiêu đề để dọn dẹp toàn bộ lịch sử của tài khoản.")

    add_h3("C. Minh Bạch Vai Trò Cầu Nối Trung Gian (Integration Bridge Transparency)")
    add_p("Giảng viên yêu cầu: 'Phải thể hiện rõ ràng cho người xem thấy Extension đang làm trung gian giữa website nào và nền tảng nào'.")
    add_p("Hệ thống đã xây dựng Thanh Trạng Thái Cầu Nối (Bridge Bar) ghim cố định ngay đầu Extension hiển thị trực quan 3 thành phần liên thông: (1) 👤 Tài khoản hiện tại, (2) 🎯 Nền tảng sức khỏe: 'Macros Calculator Platform' (đã loại bỏ số cổng 8001 để đảm bảo thẩm mỹ chuyên nghiệp), và (3) 🌐 Website công thức ẩm thực đang xem: bóc tách trực tiếp hostname bài báo (ví dụ: huongnghiepaau.com, bachhoaxanh.com...).")


    add_h1("CHƯƠNG 4: KẾT QUẢ TRIỂN KHAI, KIỂM THỬ VÀ ĐÁNH GIÁ THỰC TẾ")

    add_h2("4.1. Minh chứng Cá nhân hóa Chéo (Cross-User Verification)")
    add_p("Điểm đặc sắc của đồ án là chứng minh tính cá nhân hóa thực tế: Cùng 1 món ăn trên mạng (ví dụ món Bò Bít Tết hoặc Mì Ý Ức Gà), khi quét bằng các tài khoản có mục tiêu khác nhau sẽ cho ra kết quả hoàn toàn khác biệt:")

    table_cross = doc.add_table(rows=4, cols=4)
    table_cross.alignment = WD_TABLE_ALIGNMENT.CENTER
    cross_data = [
        ("Tài khoản / Mục tiêu", "Ngân sách Calo", "Điểm Tương thích", "Đánh giá & Khuyến nghị của AI"),
        ("user_cut (Giảm cân nhanh)", "1,600 kcal", "45/100 (Ít phù hợp)", "Món ăn có lượng calo và chất béo cao so với mức thâm hụt năng lượng cần thiết. Khuyên giảm bớt dầu bơ và tăng rau."),
        ("demouser (Duy trì cân nặng)", "2,150 kcal", "78/100 (Phù hợp)", "Năng lượng nằm trong khoảng lý tưởng cho một bữa ăn chính, phân bổ đạm và tinh bột cân đối."),
        ("user_bulk (Tăng cơ bắp)", "2,850 kcal", "92/100 (Rất phù hợp)", "Món ăn giàu Protein chất lượng cao, cung cấp nguồn năng lượng dồi dào hỗ trợ phục hồi và phát triển cơ bắp.")
    ]
    for i, row_data in enumerate(cross_data):
        row = table_cross.rows[i]
        for j, val in enumerate(row_data):
            cell = row.cells[j]
            cell.text = val
            p = cell.paragraphs[0]
            if i == 0:
                p.runs[0].bold = True
                p.runs[0].font.size = Pt(9.5)
                set_cell_background(cell, "1E3A8A") # Navy
                p.runs[0].font.color.rgb = RGBColor(255, 255, 255)
            else:
                p.runs[0].font.size = Pt(9)
                set_cell_background(cell, "F8FAFC" if i % 2 == 1 else "FFFFFF")
            set_cell_margins(cell, 60, 60, 80, 80)

    doc.add_paragraph() # Spacing

    add_h2("4.2. Kết quả Kiểm thử Tự động (Automated Test Suite)")
    add_p("Hệ thống đã xây dựng bộ kiểm thử tự động toàn diện gồm 19 kịch bản test bằng thư viện pytest. Kết quả kiểm thử đạt tỷ lệ thành công tuyệt đối 100%:")
    add_bullet("test_auth_and_profile.py (4 tests)", "Kiểm tra luồng đăng ký, đăng nhập, phân quyền JWT và xử lý hồ sơ thể trạng.")
    add_bullet("test_export.py (1 test)", "Kiểm thử xuất file JSON và CSV có cấu trúc chuẩn UTF-8.")
    add_bullet("test_macros_calculator_integration.py (3 tests)", "Kiểm thử kết nối API, ánh xạ độ tuổi/mục tiêu và đồng bộ dữ liệu với Macros-Calculator.")
    add_bullet("test_nutrition_calculator.py (5 tests)", "Kiểm thử công thức Mifflin-St Jeor (BMR), 5 mức độ vận động (TDEE) và thuật toán tính điểm tương thích.")
    add_bullet("test_personalization_comparison.py (3 tests)", "Kiểm thử tính toàn vẹn bộ dữ liệu và mô phỏng hàng loạt người dùng tổng hợp.")
    add_bullet("test_recipe_analysis.py (3 tests)", "Kiểm thử bóc tách HTML, phân hóa kết quả cá nhân hóa và quản lý/xóa lịch sử người dùng.")

    add_callout("Kết quả thực thi Pytest", "19 passed, 100% SUCCESS trong 20.85 giây.")

    add_h1("CHƯƠNG 5: KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN")
    add_p("Đồ án 'Hệ thống Trợ lý Dinh dưỡng Cá nhân hóa (AI Personalized Nutrition & Recipe Assistant)' đã giải quyết trọn vẹn yêu cầu của môn học Công nghệ phát triển ứng dụng doanh nghiệp:")
    add_bullet("Về mặt kiến trúc", "Áp dụng thành công mô hình tích hợp mở rộng nền tảng có sẵn (Macros-Calculator) thay vì phát triển rời rạc, tuân thủ nguyên tắc thiết kế hướng dịch vụ và bảo toàn dữ liệu 2 chiều.")
    add_bullet("Về mặt sản phẩm", "Chrome Extension sở hữu giao diện chuyên nghiệp, thuật toán bóc tách công thức thời gian thực thông minh trên các website Việt Nam, tính toán định lượng chính xác và mang lại giá trị thiết thực cho sức khỏe cộng đồng.")
    add_bullet("Hướng phát triển tương lai", "Tích hợp nhận diện hình ảnh món ăn trực tiếp từ camera/ảnh bài viết qua mô hình Multimodal AI và mở rộng tiện ích sang nền tảng di động.")

    # Save document with fallback in case Word has locked the primary file
    output_path = r"d:\Desktop\Năm 5-kì 1\Công nghệ phát triển ứng dụng doanh nghiệp\AI-Nutrition-Assistant\BAO_CAO_DAC_TA_DO_AN_AI_NUTRITION_ASSISTANT.docx"
    try:
        doc.save(output_path)
        print("SUCCESS: File Word created successfully at primary path.")
    except PermissionError:
        alt_path = r"d:\Desktop\Năm 5-kì 1\Công nghệ phát triển ứng dụng doanh nghiệp\AI-Nutrition-Assistant\BAO_CAO_DAC_TA_DO_AN_AI_NUTRITION_ASSISTANT_NEW.docx"
        doc.save(alt_path)
        print("SUCCESS: File Word created successfully at fallback path.")

if __name__ == "__main__":

    create_report()


