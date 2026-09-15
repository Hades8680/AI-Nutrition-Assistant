import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import os

def set_cell_background(cell, fill_hex):
    tcPr = cell._element.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill_hex)
    tcPr.append(shd)

def set_cell_margins(cell, top=80, bottom=80, left=110, right=110):
    tcPr = cell._element.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def add_heading_1(doc, text):
    h = doc.add_paragraph()
    h.paragraph_format.space_before = Pt(11)
    h.paragraph_format.space_after = Pt(4)
    h.paragraph_format.keep_with_next = True
    r = h.add_run(text)
    r.bold = True
    r.font.size = Pt(12.5)
    r.font.color.rgb = RGBColor(30, 58, 138) # Deep Navy
    return h

def add_heading_2(doc, text):
    h = doc.add_paragraph()
    h.paragraph_format.space_before = Pt(8)
    h.paragraph_format.space_after = Pt(2)
    h.paragraph_format.keep_with_next = True
    r = h.add_run(text)
    r.bold = True
    r.font.size = Pt(11)
    r.font.color.rgb = RGBColor(15, 118, 110) # Teal
    return h

def add_paragraph(doc, text, bold_prefix=None, italic=False, space_after=3):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.12
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        r_pre.bold = True
        r_pre.font.color.rgb = RGBColor(15, 23, 42)
        r_pre.font.size = Pt(10)
    r = p.add_run(text)
    r.font.size = Pt(10)
    r.font.color.rgb = RGBColor(30, 41, 59)
    if italic:
        r.italic = True
    return p

def add_bullet(doc, text, bold_prefix=None):
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.1
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        r_pre.bold = True
        r_pre.font.color.rgb = RGBColor(15, 23, 42)
        r_pre.font.size = Pt(9.5)
    r = p.add_run(text)
    r.font.size = Pt(9.5)
    r.font.color.rgb = RGBColor(51, 65, 85)
    return p

def format_table(table, header_bg="1E3A8A", alt_bg="F8FAFC"):
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for cell in table.rows[0].cells:
        set_cell_background(cell, header_bg)
        set_cell_margins(cell, 60, 60, 90, 90)
        for p in cell.paragraphs:
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            for run in p.runs:
                run.bold = True
                run.font.size = Pt(9)
                run.font.color.rgb = RGBColor(255, 255, 255)
    for r_idx in range(1, len(table.rows)):
        row = table.rows[r_idx]
        bg = alt_bg if r_idx % 2 == 1 else "FFFFFF"
        for cell in row.cells:
            set_cell_background(cell, bg)
            set_cell_margins(cell, 50, 50, 90, 90)
            for p in cell.paragraphs:
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.1
                for run in p.runs:
                    run.font.size = Pt(8.5)
                    run.font.color.rgb = RGBColor(30, 41, 59)

def add_code_block(doc, text):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table.rows[0].cells[0]
    set_cell_background(cell, "F8FAFC")
    set_cell_margins(cell, 60, 60, 100, 100)
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.05
    r = p.add_run(text)
    r.font.name = "Consolas"
    r.font.size = Pt(8)
    r.font.color.rgb = RGBColor(30, 41, 59)
    doc.add_paragraph().paragraph_format.space_after = Pt(3)

def build_compact_srs():
    doc = docx.Document()

    for section in doc.sections:
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.85)
        section.right_margin = Inches(0.85)

    style_normal = doc.styles['Normal']
    font = style_normal.font
    font.name = 'Calibri'
    font.size = Pt(10)
    font.color.rgb = RGBColor(30, 41, 59)

    # =========================================================================
    # TRANG 1: TIÊU ĐỀ, BÌA VÀ THÔNG TIN TỔNG QUAN
    # =========================================================================
    p_meta = doc.add_paragraph()
    p_meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_uni = p_meta.add_run("BÁO CÁO HỌC PHẦN: CÔNG NGHỆ PHÁT TRIỂN ỨNG DỤNG DOANH NGHIỆP\n")
    r_uni.bold = True
    r_uni.font.size = Pt(11)
    r_uni.font.color.rgb = RGBColor(100, 116, 139)

    r_doc = p_meta.add_run("ĐẶC TẢ YÊU CẦU HỆ THỐNG PHẦN MỀM (SRS)\n")
    r_doc.bold = True
    r_doc.font.size = Pt(15)
    r_doc.font.color.rgb = RGBColor(30, 58, 138)

    p_div = doc.add_paragraph()
    p_div.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_div.paragraph_format.space_after = Pt(4)
    r_line = p_div.add_run("―" * 42)
    r_line.font.color.rgb = RGBColor(13, 148, 136)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_after = Pt(2)
    r_title = p_title.add_run("TÍCH HỢP AI VÀO TIỆN ÍCH TRÌNH DUYỆT ĐỂ PHÂN TÍCH DINH DƯỠNG VÀ ĐÁNH GIÁ MỨC ĐỘ PHÙ HỢP CỦA CÔNG THỨC MÓN ĂN ĐỐI VỚI TỪNG NGƯỜI DÙNG\n")
    r_title.bold = True
    r_title.font.size = Pt(13.5)
    r_title.font.color.rgb = RGBColor(30, 58, 138)

    r_eng = p_title.add_run("AI Personalized Nutrition & Recipe Assistant")
    r_eng.italic = True
    r_eng.font.size = Pt(10.5)
    r_eng.font.color.rgb = RGBColor(15, 118, 110)

    # Info card
    t_info = doc.add_table(rows=5, cols=2)
    meta_info = [
        ("Loại tài liệu:", "Software Requirements Specification (SRS) - Bản Rút Gọn (Executive Edition)"),
        ("Nền tảng mã nguồn mở cơ sở:", "Macros Calculator (Quản lý hồ sơ thể chất & Chỉ tiêu dinh dưỡng BMR/TDEE)"),
        ("Thành phần tiện ích (Extension):", "Browser Extension Manifest V3 cho trình duyệt nền tảng Chromium (Chrome, Edge)"),
        ("Công nghệ AI tích hợp:", "LLM Service hỗ trợ bóc tách fallback, chuẩn hóa nguyên liệu & sinh khuyến nghị"),
        ("Phạm vi tài liệu:", "Đặc tả đầy đủ 13 chương, 20 chức năng (FR), 5 yêu cầu AI, 10 phi chức năng & 9 Use Cases")
    ]
    for idx, (k, v) in enumerate(meta_info):
        row = t_info.rows[idx]
        row.cells[0].paragraphs[0].add_run(k).bold = True
        row.cells[1].paragraphs[0].add_run(v)
    format_table(t_info, header_bg="F1F5F9", alt_bg="F8FAFC")
    for c in t_info.rows[0].cells:
        for r in c.paragraphs[0].runs:
            r.font.color.rgb = RGBColor(30, 41, 59)

    add_heading_2(doc, "Mục lục cấu trúc tài liệu (13 Chương)")
    t_toc = doc.add_table(rows=5, cols=3)
    toc_data = [
        ("Chương 1: Giới thiệu đề tài", "Chương 6: Yêu cầu chức năng (FR)", "Chương 11: Đặc tả Ca sử dụng (UC)"),
        ("Chương 2: Mô tả bài toán", "Chương 7: Chi tiết Cá nhân hóa", "Chương 12: Đặc tả dữ liệu Vào / Ra"),
        ("Chương 3: Phạm vi (In/Out Scope)", "Chương 8: Yêu cầu AI (AI-xx)", "Chương 13: Kiến trúc khái niệm"),
        ("Chương 4: Các tác nhân (Actors)", "Chương 9: Yêu cầu dữ liệu", "Kết luận & Nghiệm thu"),
        ("Chương 5: Quy trình nghiệp vụ", "Chương 10: Yêu cầu phi chức năng", "")
    ]
    for r_i, row in enumerate(toc_data):
        for c_i, text in enumerate(row):
            t_toc.rows[r_i].cells[c_i].paragraphs[0].text = text
            if text:
                t_toc.rows[r_i].cells[c_i].paragraphs[0].runs[0].font.size = Pt(8.5)
    format_table(t_toc, header_bg="1E3A8A", alt_bg="FFFFFF")

    doc.add_page_break()

    # =========================================================================
    # TRANG 2: CHƯƠNG 1 - GIỚI THIỆU & CHƯƠNG 2 - MÔ TẢ BÀI TOÁN
    # =========================================================================
    add_heading_1(doc, "CHƯƠNG 1 — GIỚI THIỆU ĐỀ TÀI")
    add_paragraph(doc, "Tích hợp AI vào tiện ích trình duyệt để phân tích dinh dưỡng và đánh giá mức độ phù hợp của công thức món ăn đối với từng người dùng (AI Personalized Nutrition & Recipe Assistant).", bold_prefix="1.1. Tên đề tài: ")
    add_paragraph(doc, "Trong thời đại kỹ thuật số, Internet là nơi người dùng tiếp cận hàng triệu công thức nấu ăn trực tuyến. Tuy nhiên, đại đa số các công thức chỉ hướng dẫn cách chế biến mà thiếu hụt thông tin định lượng dinh dưỡng chính xác hoặc tách rời khỏi đặc điểm sinh học và mục tiêu thể chất của người đọc. Đề tài kết hợp nền tảng tính toán dinh dưỡng mã nguồn mở Macros Calculator với tiện ích trình duyệt (Browser Extension) và Trí tuệ nhân tạo (AI) nhằm xây dựng trợ lý phân tích và đánh giá dinh dưỡng cá nhân hóa theo thời gian thực.", bold_prefix="1.2. Bối cảnh: ")
    add_paragraph(doc, "Loại bỏ hoàn toàn rào cản thao tác thủ công (phải copy từng nguyên liệu qua app tính calo), khắc phục sự không đồng nhất về văn phong và đơn vị đo lường ẩm thực, đồng thời cung cấp góc nhìn cá nhân hóa: cùng một món ăn nhưng sẽ phù hợp hay không tùy theo mục tiêu của từng người.", bold_prefix="1.3. Lý do thực hiện: ")
    add_paragraph(doc, "Tự động trích xuất và chuẩn hóa nguyên liệu từ trang web bất kỳ; tính toán định lượng chính xác Calo/Macros; so sánh với ngân sách dinh dưỡng của người dùng; sinh điểm số tương thích và khuyến nghị bằng AI.", bold_prefix="1.4. Mục tiêu cốt lõi: ")
    add_paragraph(doc, "Người ăn kiêng giảm cân/tăng cơ, người tập thể thao/fitness, người nấu ăn gia đình chú trọng sức khỏe và người dùng phổ thông cần theo dõi dinh dưỡng hàng ngày.", bold_prefix="1.5. Đối tượng sử dụng: ")
    add_paragraph(doc, "Hệ thống hỗ trợ thông tin dinh dưỡng tổng quát, không đóng vai trò chẩn đoán y khoa, không kê đơn điều trị bệnh lý, và không nhận diện hình ảnh món ăn qua camera thời gian thực.", bold_prefix="1.6. Giới hạn hệ thống: ")

    add_heading_1(doc, "CHƯƠNG 2 — MÔ TẢ BÀI TOÁN")
    add_paragraph(doc, "Người dùng đọc công thức nấu ăn trực tuyến -> Phân vân về lượng Calo và Macros -> Phải copy thủ công từng nguyên liệu đi tra cứu -> Không biết món có làm vượt ngân sách calo của bản thân hay không -> Nản lòng bỏ qua.", bold_prefix="Quy trình hiện tại của người dùng: ")
    add_paragraph(doc, "Các trở ngại lớn trong thực tế:", bold_prefix="Vấn đề trọng tâm: ")
    add_bullet(doc, "Không biết chính xác Calories và phân bổ Protein/Carbs/Fat của món ăn do bài viết không cung cấp.")
    add_bullet(doc, "Tên nguyên liệu và đơn vị phi chuẩn: muỗng, chén, quả, lát hoặc mô tả tiếp thị ('thịt nạc tươi ngon').")
    add_bullet(doc, "Cấu trúc web phân tán: Mỗi trang web bài viết trình bày bố cục HTML hoàn toàn khác nhau.")
    add_bullet(doc, "Thiếu tương quan cá nhân: Một món ăn 600 kcal có thể tốt cho người xả cơ nhưng phá vỡ kế hoạch giảm mỡ.")
    add_paragraph(doc, "Làm thế nào để hệ thống tự động hiểu một công thức trực tuyến và đánh giá nó dựa trên nhu cầu dinh dưỡng cá nhân của từng người dùng?", bold_prefix="Câu hỏi bài toán: ", italic=True)

    doc.add_page_break()

    # =========================================================================
    # TRANG 3: CHƯƠNG 3 - PHẠM VI & CHƯƠNG 4 - CÁC TÁC NHÂN
    # =========================================================================
    add_heading_1(doc, "CHƯƠNG 3 — PHẠM VI ĐỀ TÀI")
    
    t_scope = doc.add_table(rows=8, cols=2)
    t_scope.rows[0].cells[0].paragraphs[0].text = "Trong phạm vi (In-Scope - MVP)"
    t_scope.rows[0].cells[1].paragraphs[0].text = "Ngoài phạm vi (Out-of-Scope)"
    scope_pairs = [
        ("Tiện ích mở rộng Chrome/Chromium (Manifest V3)", "Chẩn đoán bệnh lý, điều trị y tế hoặc kê đơn dinh dưỡng"),
        ("Xác thực & đồng bộ hồ sơ dinh dưỡng từ Macros Calculator", "Cam kết bóc tách 100% mọi website có kỹ thuật chống bot tinh vi"),
        ("Phát hiện công thức (DOM Schema & AI Fallback)", "Nhận diện món ăn hoặc khẩu phần qua Camera thời gian thực"),
        ("Chuẩn hóa tên thực phẩm & đơn vị đo lường sang hệ mét", "OCR nhận diện thực đơn/hóa đơn nhà hàng từ ảnh chụp nghiêng mờ"),
        ("Tính toán số học xác định: Calories, Protein, Carbs, Fat", "Trợ lý tương tác bằng giọng nói (Voice Assistant)"),
        ("Chấm điểm tương thích cá nhân (0 - 100) theo mục tiêu", "Huấn luyện mô hình ngôn ngữ lớn (LLM) từ đầu"),
        ("AI sinh giải thích và đề xuất thay thế nguyên liệu", "Tự động đặt mua nguyên liệu trực tuyến")
    ]
    for idx, (ins, outs) in enumerate(scope_pairs):
        r = t_scope.rows[idx+1]
        r.cells[0].paragraphs[0].text = f"• {ins}"
        r.cells[1].paragraphs[0].text = f"• {outs}"
    format_table(t_scope)

    add_heading_1(doc, "CHƯƠNG 4 — CÁC TÁC NHÂN CỦA HỆ THỐNG (ACTORS)")
    t_actors = doc.add_table(rows=6, cols=3)
    t_actors.rows[0].cells[0].paragraphs[0].text = "Tác nhân (Actor)"
    t_actors.rows[0].cells[1].paragraphs[0].text = "Bản chất / Vai trò"
    t_actors.rows[0].cells[2].paragraphs[0].text = "Hành vi và Trách nhiệm chính"
    actors_data = [
        ("Actor 1: Người dùng (User)", "Con người / Thụ hưởng", "Đăng nhập, mở web recipe, yêu cầu phân tích, xem dinh dưỡng, điểm phù hợp, khuyến nghị AI, lưu & export."),
        ("Actor 2: Browser Extension", "Client-side UI & Agent", "Nhúng vào trang web hiện hành, quét DOM phát hiện recipe, trích xuất dữ liệu thô và hiển thị giao diện báo cáo."),
        ("Actor 3: Macros Calculator Platform", "Open-source Foundation", "Cung cấp xác thực tài khoản, lưu trữ thông số thể chất sinh học và chỉ tiêu mục tiêu (Calories, Protein, Carbs, Fat)."),
        ("Actor 4: Nutrition Data Provider", "Dịch vụ dữ liệu ngoài", "Tiếp nhận tên nguyên liệu chuẩn hóa và cung cấp số liệu năng lượng và dinh dưỡng định lượng trên 100g thực phẩm."),
        ("Actor 5: AI Service Engine", "Dịch vụ AI / Middleware", "Hỗ trợ bóc tách fallback, chuẩn hóa nguyên liệu và sinh lời giải thích / khuyến nghị cá nhân hóa (Không phải là người dùng).")
    ]
    for idx, (a, b, c) in enumerate(actors_data):
        r = t_actors.rows[idx+1]
        r.cells[0].paragraphs[0].text = a
        r.cells[0].paragraphs[0].runs[0].bold = True
        r.cells[1].paragraphs[0].text = b
        r.cells[2].paragraphs[0].text = c
    format_table(t_actors)

    doc.add_page_break()

    # =========================================================================
    # TRANG 4: CHƯƠNG 5 - QUY TRÌNH NGHIỆP VỤ TỔNG THỂ
    # =========================================================================
    add_heading_1(doc, "CHƯƠNG 5 — MÔ TẢ QUY TRÌNH NGHIỆP VỤ")
    add_paragraph(doc, "Hệ thống vận hành theo chu trình 14 bước khép kín từ lúc phát hiện món ăn đến khi cung cấp khuyến nghị:")

    t_biz = doc.add_table(rows=15, cols=3)
    t_biz.rows[0].cells[0].paragraphs[0].text = "Bước"
    t_biz.rows[0].cells[1].paragraphs[0].text = "Thao tác nghiệp vụ"
    t_biz.rows[0].cells[2].paragraphs[0].text = "Chi tiết xử lý & Thành phần tham gia"

    biz_steps = [
        ("01", "Đăng nhập tiện ích", "Người dùng đăng nhập trên Browser Extension; xác thực qua API Macros Calculator."),
        ("02", "Đồng bộ hồ sơ dinh dưỡng", "Tiện ích nạp mục tiêu cá nhân: Calorie target và tỷ lệ Macro (Protein, Carbs, Fat)."),
        ("03", "Mở trang web công thức", "Người dùng truy cập vào một trang bài viết nấu ăn bất kỳ trên trình duyệt web."),
        ("04", "Phát hiện công thức", "Extension tự động kiểm tra Schema.org Recipe hoặc cấu trúc từ khóa trong cây DOM."),
        ("05", "Trích xuất recipe thô", "Bóc tách tên món, số khẩu phần và danh sách chuỗi nguyên liệu (sử dụng AI fallback nếu cần)."),
        ("06", "Chuẩn hóa nguyên liệu", "AI Service phân rã định lượng, chuẩn hóa danh pháp thực phẩm và quy đổi đơn vị về gram/ml."),
        ("07", "Tra cứu dinh dưỡng chuẩn", "Truy vấn cơ sở dữ liệu thực phẩm để lấy Calo, Protein, Carbs, Fat trên 100g cho từng nguyên liệu."),
        ("08", "Tính toán dinh dưỡng tổng", "Hệ thống tính tổng năng lượng và macros của toàn bộ món ăn bằng công thức số học xác định."),
        ("09", "Quy đổi theo khẩu phần", "Chia đều các chỉ số dinh dưỡng tổng cho số lượng khẩu phần ăn (servings)."),
        ("10", "Đối soát với chỉ tiêu cá nhân", "Tính tỷ trọng phần trăm đóng góp của một khẩu phần so với ngân sách dinh dưỡng ngày của người dùng."),
        ("11", "Tính điểm tương thích", "Thuật toán hệ thống tính điểm số (0 - 100) và xác định mức độ phù hợp (từ Không phù hợp đến Rất phù hợp)."),
        ("12", "Sinh giải thích & khuyến nghị", "AI Service diễn giải lý do điểm số và gợi ý cách gia giảm, thay thế nguyên liệu thực tế."),
        ("13", "Hiển thị kết quả trên UI", "Render báo cáo trực quan lên giao diện Extension tại tab hiện hành."),
        ("14", "Lưu trữ / Xuất dữ liệu", "Người dùng có thể lưu công thức vào thư viện yêu thích hoặc xuất ra định dạng JSON/CSV.")
    ]
    for idx, (st, act, det) in enumerate(biz_steps):
        r = t_biz.rows[idx+1]
        r.cells[0].paragraphs[0].text = st
        r.cells[0].paragraphs[0].runs[0].bold = True
        r.cells[1].paragraphs[0].text = act
        r.cells[1].paragraphs[0].runs[0].bold = True
        r.cells[2].paragraphs[0].text = det
    format_table(t_biz)

    doc.add_page_break()

    # =========================================================================
    # TRANG 5 & 6: CHƯƠNG 6 - YÊU CẦU CHỨC NĂNG (FR-01 ĐẾN FR-20)
    # =========================================================================
    add_heading_1(doc, "CHƯƠNG 6 — YÊU CẦU CHỨC NĂNG (FUNCTIONAL REQUIREMENTS)")
    add_paragraph(doc, "Bảng đặc tả chuẩn mực 20 yêu cầu chức năng (FR-01 đến FR-20) theo cấu trúc chuẩn phân tích nghiệp vụ:")

    fr_table_1 = [
        ("FR-01", "Đăng nhập người dùng", "Xác thực phiên làm việc", "Tên đăng nhập, Mật khẩu / Token", "Xác thực qua Macros Calculator API", "Token phiên hợp lệ", "Sai thông tin -> Cảnh báo"),
        ("FR-02", "Xem hồ sơ dinh dưỡng", "Kiểm tra chỉ tiêu áp dụng", "User ID, Session Token", "Lấy dữ liệu BMR/TDEE, Macros target", "Bảng chỉ tiêu cá nhân", "Chưa có -> Yêu cầu cài đặt"),
        ("FR-03", "Phát hiện recipe", "Tự động nhận biết công thức", "DOM trang web hiện tại", "Quét thẻ Schema.org hoặc từ khóa DOM", "Cờ hasRecipe (True/False)", "Không có recipe -> Báo trang tin"),
        ("FR-04", "Trích xuất recipe", "Thu thập dữ liệu bài viết", "Vùng DOM công thức", "Bóc tách Tên, Khẩu phần, Nguyên liệu", "Dữ liệu recipe thô", "Cấu trúc lạ -> Kích hoạt AI Fallback"),
        ("FR-05", "Chuẩn hóa nguyên liệu", "Quy đổi về chuẩn cơ sở", "Chuỗi nguyên liệu thô", "Phân rã tên, số lượng, đổi đơn vị sang gram", "Danh mục nguyên liệu chuẩn", "Gia vị mờ -> Ước lượng tối thiểu"),
        ("FR-06", "Tra cứu nutrition", "Lấy chỉ số dinh dưỡng chuẩn", "Tên thực phẩm, Khối lượng", "Truy vấn database dinh dưỡng tiêu chuẩn", "Chỉ số Calo/Macros trên 100g", "Không thấy -> Tìm loại tương đương"),
        ("FR-07", "Tính nutrition tổng", "Xác định tổng calo món ăn", "Bảng dinh dưỡng nguyên liệu", "Cộng dồn số học: Tổng Calo, P, C, F", "Bộ chỉ số dinh dưỡng tổng", "Thiếu số liệu -> Cảnh báo bao quát"),
        ("FR-08", "Tính nutrition theo serving", "Định lượng cho 1 suất ăn", "Dinh dưỡng tổng, Số serving", "Phép chia: Nutrition / Servings", "Dinh dưỡng 1 khẩu phần", "Serving = 0 -> Mặc định gán = 1"),
        ("FR-09", "Lấy nutrition profile", "Truy xuất chỉ tiêu đối chiếu", "User ID", "Truy xuất ngân sách calo & macro bữa ăn", "Đối tượng mục tiêu người dùng", "Mất kết nối -> Lấy cache gần nhất"),
        ("FR-10", "Đối chiếu công thức - target", "Xác định tỷ trọng dinh dưỡng", "Dinh dưỡng khẩu phần, Target", "Tính % Calorie, % Protein, % Carb, % Fat", "Tỷ lệ phần trăm đóng góp", "Target = 0 -> Xử lý an toàn")
    ]

    t_fr1 = doc.add_table(rows=len(fr_table_1)+1, cols=7)
    headers_fr = ["Mã YC", "Tên chức năng", "Mục đích", "Đầu vào", "Xử lý nghiệp vụ", "Đầu ra", "Ngoại lệ"]
    for i, h in enumerate(headers_fr):
        t_fr1.rows[0].cells[i].paragraphs[0].text = h
    for idx, r_data in enumerate(fr_table_1):
        row = t_fr1.rows[idx+1]
        for c_i, val in enumerate(r_data):
            row.cells[c_i].paragraphs[0].text = val
            if c_i == 0 or c_i == 1:
                row.cells[c_i].paragraphs[0].runs[0].bold = True
    format_table(t_fr1)

    doc.add_page_break()

    add_heading_2(doc, "Chương 6 (tiếp theo): Danh mục Yêu cầu chức năng FR-11 đến FR-20")

    fr_table_2 = [
        ("FR-11", "Tính Personal Compatibility", "Lượng hóa mức độ phù hợp", "Khẩu phần & User target", "Thuật toán trừ điểm phạt xác định (0-100)", "Điểm tương thích & Nhãn", "Thuật toán thuần toán học 100%"),
        ("FR-12", "AI giải thích kết quả", "Diễn giải ngữ nghĩa dễ hiểu", "Dinh dưỡng, Điểm số, Target", "AI sinh lời giải thích vì sao phù hợp/chưa", "Đoạn văn tóm tắt tiếng Việt", "AI lỗi -> Dùng câu mẫu logic"),
        ("FR-13", "AI đưa khuyến nghị", "Đề xuất tối ưu món ăn", "Nguyên liệu, macros lệch", "AI gợi ý thay thế, giảm bớt liều lượng", "Danh sách 2-4 lời khuyên", "Đã tối ưu -> Gợi ý món phụ"),
        ("FR-14", "Hiển thị kết quả trên UI", "Truyền tải thông tin trực quan", "Dữ liệu phân tích hoàn chỉnh", "Render giao diện popup/panel tại chỗ", "Giao diện đồ họa tiện ích", "Lỗi màn hình -> Thu gọn tối giản"),
        ("FR-15", "Lưu recipe", "Lưu trữ món ăn yêu thích", "Thao tác người dùng", "Lưu tên món, URL, dinh dưỡng, điểm số", "Trạng thái 'Đã lưu' thành công", "Đã lưu -> Cho phép cập nhật"),
        ("FR-16", "Xem lịch sử", "Tra cứu lại món đã phân tích", "Lệnh mở tab Lịch sử", "Truy xuất danh sách sắp xếp theo ngày", "Bảng danh sách lịch sử", "Lịch sử rỗng -> Hiện hướng dẫn"),
        ("FR-17", "Export JSON", "Sao lưu dữ liệu phân tích", "Lựa chọn Export JSON", "Tuần tự hóa đối tượng thành chuỗi JSON", "Tệp .json tải về máy", "Chặn tải file -> Yêu cầu quyền"),
        ("FR-18", "Export CSV", "Xuất bảng mở trên Excel", "Lựa chọn Export CSV", "Định dạng bảng phân tách phẩy (UTF-8 BOM)", "Tệp .csv tải về máy", "Dấu phẩy trong tên -> Đóng ngoặc"),
        ("FR-19", "Thay đổi serving", "Linh hoạt tính theo số người", "Số khẩu phần mới", "Nhân hệ số tỷ lệ và cập nhật lại số liệu", "Số liệu dinh dưỡng mới", "Nhập âm/0 -> Giới hạn min 0.5"),
        ("FR-20", "Xử lý lỗi hệ thống", "Đảm bảo trải nghiệm liên tục", "Mã lỗi mạng/API/DOM", "Bắt lỗi và chuyển thành thông báo thân thiện", "Hộp thoại hướng dẫn xử lý", "Lỗi nặng -> Thông báo bảo trì")
    ]

    t_fr2 = doc.add_table(rows=len(fr_table_2)+1, cols=7)
    for i, h in enumerate(headers_fr):
        t_fr2.rows[0].cells[i].paragraphs[0].text = h
    for idx, r_data in enumerate(fr_table_2):
        row = t_fr2.rows[idx+1]
        for c_i, val in enumerate(r_data):
            row.cells[c_i].paragraphs[0].text = val
            if c_i == 0 or c_i == 1:
                row.cells[c_i].paragraphs[0].runs[0].bold = True
    format_table(t_fr2)

    doc.add_page_break()

    # =========================================================================
    # TRANG 7: CHƯƠNG 7 - CHI TIẾT CÁ NHÂN HÓA (PERSONALIZATION)
    # =========================================================================
    add_heading_1(doc, "CHƯƠNG 7 — CHI TIẾT CÁ NHÂN HÓA (PERSONALIZATION)")
    add_paragraph(doc, "Mô hình toán học cốt lõi:", bold_prefix="7.1. Nguyên lý vận hành: ")
    add_paragraph(doc, "Recipe Nutrition (Dinh dưỡng món) + User Nutrition Target (Mục tiêu cá nhân) = Personalized Analysis (Đánh giá cá nhân hóa)", italic=True)
    add_paragraph(doc, "Hệ thống lấy định mức 1 bữa ăn chuẩn bằng 30% đến 35% tổng ngân sách dinh dưỡng trong ngày của người dùng để làm mốc đối chuẩn khách quan.")

    add_heading_2(doc, "7.2. Ví dụ minh họa tình huống thực tế")
    t_ex = doc.add_table(rows=3, cols=2)
    t_ex.rows[0].cells[0].paragraphs[0].text = "Đối tượng phân tích"
    t_ex.rows[0].cells[1].paragraphs[0].text = "Thông số chi tiết"
    t_ex.rows[1].cells[0].paragraphs[0].text = "Hồ sơ User (Giảm cân):"
    t_ex.rows[1].cells[0].paragraphs[0].runs[0].bold = True
    t_ex.rows[1].cells[1].paragraphs[0].text = "Target Calories: 2300 kcal/ngày | Target Protein: 160g/ngày | Carbs: 230g | Fat: 60g"
    t_ex.rows[2].cells[0].paragraphs[0].text = "Công thức Recipe xem:"
    t_ex.rows[2].cells[0].paragraphs[0].runs[0].bold = True
    t_ex.rows[2].cells[1].paragraphs[0].text = "1 Khẩu phần: 550 kcal | Protein: 42g | Carbs: 31g | Fat: 22g"
    format_table(t_ex)

    add_paragraph(doc, "Đánh giá kết quả:", bold_prefix="Kết luận đối soát: ")
    add_bullet(doc, "Tỷ lệ calo đóng góp: 23.9% ngân sách ngày (hoàn toàn an toàn trong hạn mức bữa ăn 30%).")
    add_bullet(doc, "Tỷ lệ Protein đáp ứng: 26.3% nhu cầu ngày với lượng tinh bột rất thấp (31g) -> Rất có lợi cho duy trì cơ khi siết mỡ.")
    add_bullet(doc, "Điểm tương thích số học: 82/100 -> Xếp loại 'Phù hợp'.")

    add_heading_2(doc, "7.3. Thang đánh giá mức độ phù hợp với người dùng")
    t_scale = doc.add_table(rows=6, cols=3)
    t_scale.rows[0].cells[0].paragraphs[0].text = "Khoảng điểm"
    t_scale.rows[0].cells[1].paragraphs[0].text = "Mức độ phù hợp với bạn"
    t_scale.rows[0].cells[2].paragraphs[0].text = "Định hướng ý nghĩa dinh dưỡng"
    scale_rows = [
        ("0 – 30", "Không phù hợp", "Món ăn lệch nghiêm trọng với mục tiêu (quá nhiều calo/chất béo hoặc thiếu hụt hoàn toàn dinh dưỡng)."),
        ("31 – 50", "Ít phù hợp", "Món ăn có sự chênh lệch lớn về tỷ lệ macro; chỉ nên ăn lượng nhỏ hoặc cần thay đổi lớn trong nguyên liệu."),
        ("51 – 70", "Khá phù hợp", "Món ăn chấp nhận được cho bữa ăn thông thường nhưng chưa thực sự tối ưu cho mục tiêu cá nhân."),
        ("71 – 85", "Phù hợp", "Món ăn đáp ứng tốt tỷ lệ dinh dưỡng bữa ăn chuẩn; calo và macros nằm trong vùng kiểm soát tốt."),
        ("86 – 100", "Rất phù hợp", "Món ăn lý tưởng, cân bằng năng lượng và dưỡng chất hoàn hảo với mục tiêu của người dùng.")
    ]
    for idx, (sc, lab, exp) in enumerate(scale_rows):
        r = t_scale.rows[idx+1]
        r.cells[0].paragraphs[0].text = sc
        r.cells[0].paragraphs[0].runs[0].bold = True
        r.cells[1].paragraphs[0].text = lab
        r.cells[1].paragraphs[0].runs[0].bold = True
        r.cells[2].paragraphs[0].text = exp
    format_table(t_scale)

    add_paragraph(doc, "Điểm số tương thích (Compatibility Score) bắt buộc do thuật toán số học xác định của hệ thống tính toán dựa trên độ lệch định lượng. AI chỉ tiếp nhận kết quả để sinh lời giải thích và khuyến nghị ẩm thực, không tự suy đoán điểm số.", bold_prefix="Nguyên tắc cốt lõi: ", italic=True)

    doc.add_page_break()

    # =========================================================================
    # TRANG 8: CHƯƠNG 8 - YÊU CẦU AI & CHƯƠNG 9 - YÊU CẦU DỮ LIỆU
    # =========================================================================
    add_heading_1(doc, "CHƯƠNG 8 — YÊU CẦU TRÍ TUỆ NHÂN TẠO (AI REQUIREMENTS)")
    add_paragraph(doc, "Hệ thống phân tách rành mạch 5 yêu cầu ứng dụng AI chuyên biệt:")

    t_ai = doc.add_table(rows=6, cols=3)
    t_ai.rows[0].cells[0].paragraphs[0].text = "Mã AI"
    t_ai.rows[0].cells[1].paragraphs[0].text = "Tác vụ Trí tuệ nhân tạo"
    t_ai.rows[0].cells[2].paragraphs[0].text = "Mục tiêu và Phạm vi ứng dụng cụ thể"
    ai_data = [
        ("AI-01", "Recipe extraction fallback", "Trích xuất công thức khi trang web không có Schema.org; lọc bỏ quảng cáo và trả về JSON có cấu trúc."),
        ("AI-02", "Ingredient extraction", "Phân rã chuỗi văn bản tự do thành các trường rời rạc: Số lượng, Đơn vị, Tên thực phẩm, Ghi chú chế biến."),
        ("AI-03", "Ingredient normalization", "Loại bỏ từ ngữ tiếp thị, chuẩn hóa tên thực phẩm về danh pháp cơ sở và quy đổi đơn vị đo lường sang gram/ml."),
        ("AI-04", "Personalized explanation", "Dựa trên điểm số xác định và mục tiêu người dùng, sinh đoạn văn giải thích lý do món ăn phù hợp hoặc chưa phù hợp."),
        ("AI-05", "Personalized recommendation", "Chỉ ra nguyên liệu gây mất cân đối; gợi ý thay thế nguyên liệu lành mạnh hơn hoặc giảm bớt liều lượng gia vị.")
    ]
    for idx, (c, t, d) in enumerate(ai_data):
        r = t_ai.rows[idx+1]
        r.cells[0].paragraphs[0].text = c
        r.cells[0].paragraphs[0].runs[0].bold = True
        r.cells[1].paragraphs[0].text = t
        r.cells[1].paragraphs[0].runs[0].bold = True
        r.cells[2].paragraphs[0].text = d
    format_table(t_ai)

    add_paragraph(doc, "AI KHÔNG trực tiếp quyết định hay suy đoán các giá trị Calories, Protein, Carbs và Fat. Các giá trị này bắt buộc phải lấy từ cơ sở dữ liệu dinh dưỡng tiêu chuẩn thông qua phép tính số học xác định.", bold_prefix="Ràng buộc bất biến: ", italic=True)

    add_heading_1(doc, "CHƯƠNG 9 — YÊU CẦU DỮ LIỆU")
    add_paragraph(doc, "Phân loại 5 nhóm dữ liệu và luân chuyển thông tin trong toàn bộ hệ sinh thái:")

    t_datamatrix = doc.add_table(rows=6, cols=4)
    t_datamatrix.rows[0].cells[0].paragraphs[0].text = "Nhóm dữ liệu"
    t_datamatrix.rows[0].cells[1].paragraphs[0].text = "Nguồn cung cấp"
    t_datamatrix.rows[0].cells[2].paragraphs[0].text = "Mục đích sử dụng"
    t_datamatrix.rows[0].cells[3].paragraphs[0].text = "Đầu ra đại diện"
    dmatrix = [
        ("User Data", "Macros Calculator", "Định danh và xác định thể trạng sinh học", "Hồ sơ thể chất cá nhân"),
        ("Nutrition Target", "Macros Calculator", "Cung cấp chuẩn tham chiếu để đối soát", "Ngân sách Calo & Macro ngày"),
        ("Recipe Data", "Website (DOM/AI)", "Thu thập cấu trúc nguyên liệu món ăn", "Đối tượng công thức chuẩn"),
        ("Nutrition Data", "Nutrition Provider", "Cung cấp chỉ số dinh dưỡng khách quan", "Bảng tra cứu Calo/Macro thành phần"),
        ("Analysis Data", "Hệ thống xác định + AI", "Cung cấp báo cáo toàn diện cho người dùng", "Báo cáo dinh dưỡng & Khuyến nghị")
    ]
    for idx, (d, s, p, o) in enumerate(dmatrix):
        r = t_datamatrix.rows[idx+1]
        r.cells[0].paragraphs[0].text = d
        r.cells[0].paragraphs[0].runs[0].bold = True
        r.cells[1].paragraphs[0].text = s
        r.cells[2].paragraphs[0].text = p
        r.cells[3].paragraphs[0].text = o
    format_table(t_datamatrix)

    doc.add_page_break()

    # =========================================================================
    # TRANG 9: CHƯƠNG 10 - YÊU CẦU PHI CHỨC NĂNG (NFR-01 ĐẾN NFR-10)
    # =========================================================================
    add_heading_1(doc, "CHƯƠNG 10 — YÊU CẦU PHI CHỨC NĂNG (NON-FUNCTIONAL REQUIREMENTS)")
    add_paragraph(doc, "Hệ thống đáp ứng 10 tiêu chuẩn chất lượng và độ tin cậy vận hành:")

    t_nfr = doc.add_table(rows=11, cols=3)
    t_nfr.rows[0].cells[0].paragraphs[0].text = "Mã NFR"
    t_nfr.rows[0].cells[1].paragraphs[0].text = "Tiêu chuẩn chất lượng"
    t_nfr.rows[0].cells[2].paragraphs[0].text = "Chỉ số cam kết cụ thể"

    nfr_data = [
        ("NFR-01", "Hiệu năng (Performance)", "Trích xuất DOM <= 1.5s; Toàn bộ chu trình phân tích <= 5.0s trong điều kiện mạng bình thường."),
        ("NFR-02", "Bảo mật (Security)", "Giao thức truyền dữ liệu mã hóa HTTPS/TLS 1.3; Khóa API và Token được bảo vệ an toàn ở backend."),
        ("NFR-03", "Riêng tư dữ liệu (Privacy)", "Chỉ đọc dữ liệu tại tab mà người dùng chủ động yêu cầu phân tích; không theo dõi lịch sử duyệt web khác."),
        ("NFR-04", "Khả năng tương thích", "Hỗ trợ hoàn toàn các trình duyệt nền tảng Chromium (Chrome, Edge, Brave) từ phiên bản 110 trở lên."),
        ("NFR-05", "Độ tin cậy & Sẵn sàng", "Thời gian khả dụng hệ thống Uptime >= 99.0%; Độ chính xác toán học dinh dưỡng đạt 100%."),
        ("NFR-06", "Khả năng mở rộng", "Kiến trúc máy chủ Stateless, hỗ trợ mở rộng ngang; Cơ chế Cache giảm thiểu tải gọi API ngoài."),
        ("NFR-07", "Khả năng sử dụng (Usability)", "Giao diện tiếng Việt trực quan, phản hồi kết quả sau 1-2 click; Thiết kế màu sắc tương phản rõ ràng."),
        ("NFR-08", "Khả năng bảo trì", "Kiến trúc mô-đun tách biệt (Content Script, Service Worker, UI); Dễ dàng đổi mô hình LLM khi cần."),
        ("NFR-09", "Khả năng phục hồi khi lỗi", "Khi AI Service lỗi/hết quota, hệ thống vẫn hiển thị đầy đủ bảng calo và điểm số tương thích xác định."),
        ("NFR-10", "Khả năng kiểm thử", "Mọi hàm tính toán số học đạt độ bao phủ kiểm thử (Unit Test Coverage) >= 90%; Có môi trường Mock API.")
    ]
    for idx, (m, tc, cs) in enumerate(nfr_data):
        r = t_nfr.rows[idx+1]
        r.cells[0].paragraphs[0].text = m
        r.cells[0].paragraphs[0].runs[0].bold = True
        r.cells[1].paragraphs[0].text = tc
        r.cells[1].paragraphs[0].runs[0].bold = True
        r.cells[2].paragraphs[0].text = cs
    format_table(t_nfr)

    doc.add_page_break()

    # =========================================================================
    # TRANG 10 & 11: CHƯƠNG 11 - ĐẶC TẢ CA SỬ DỤNG (UC-01 ĐẾN UC-09)
    # =========================================================================
    add_heading_1(doc, "CHƯƠNG 11 — CA SỬ DỤNG (USE CASES)")
    add_paragraph(doc, "Đặc tả kịch bản 9 ca sử dụng chính trong hệ thống:")

    uc_part1 = [
        ("UC-01: Đăng nhập", "Người dùng", "Xác thực phiên làm việc tiện ích với Macros Calculator.",
         "Mở Extension -> Nhập tài khoản/mật khẩu -> Xác thực qua API -> Lưu Token và chuyển màn hình chính.",
         "Tự động đồng bộ nếu đã đăng nhập trên web cùng trình duyệt.", "Sai mật khẩu; hiển thị thông báo lỗi."),

        ("UC-02: Xem hồ sơ dinh dưỡng", "Người dùng", "Kiểm tra chỉ tiêu dinh dưỡng hiện tại đang áp dụng.",
         "Vào tab Hồ sơ -> Gọi API Macros Calculator -> Hiển thị BMR/TDEE và mục tiêu Calo/Macros.",
         "Nhấn nút 'Cập nhật' để đồng bộ lại chỉ số mới.", "Mất kết nối mạng; nạp dữ liệu lưu tạm trong cache."),

        ("UC-03: Phân tích công thức", "Người dùng", "Bóc tách và phân tích toàn bộ một công thức trên trang web.",
         "Mở trang công thức -> Bấm 'Phân tích' -> Quét DOM -> Chuẩn hóa nguyên liệu -> Tra cứu dinh dưỡng -> Trả kết quả.",
         "Kích hoạt AI Fallback nếu trang không có Schema chuẩn.", "Trang không có recipe; hiển thị thông báo không tìm thấy."),

        ("UC-04: Xem nutrition", "Người dùng", "Nắm bắt chi tiết Calo và các chất đa lượng của món ăn.",
         "Xem thẻ tổng quan Calo, Protein, Carbs, Fat của 1 khẩu phần -> Xem biểu đồ phân bổ -> Xem bảng từng nguyên liệu.",
         "Điều chỉnh số lượng khẩu phần để cập nhật số liệu mới.", "Không có ngoại lệ.")
    ]

    for code, actor, goal, main_f, alt_f, exc_f in uc_part1:
        add_heading_2(doc, code)
        add_paragraph(doc, actor, bold_prefix="Tác nhân: ")
        add_paragraph(doc, goal, bold_prefix="Mục tiêu: ")
        add_paragraph(doc, main_f, bold_prefix="Luồng sự kiện chính: ")
        add_paragraph(doc, alt_f, bold_prefix="Luồng thay thế: ")
        add_paragraph(doc, exc_f, bold_prefix="Luồng ngoại lệ: ")

    doc.add_page_break()

    add_heading_2(doc, "Chương 11 (tiếp theo): Đặc tả Ca sử dụng UC-05 đến UC-09")

    uc_part2 = [
        ("UC-05: Xem mức độ phù hợp", "Người dùng", "Biết món ăn có tương thích với mục tiêu của bản thân không.",
         "Hệ thống đối chiếu dinh dưỡng với chỉ tiêu -> Tính điểm (0-100) -> Hiển thị huy hiệu điểm số & % đóng góp trong ngày.",
         "Người dùng chưa đăng nhập -> Nhắc nhở đăng nhập để xem đánh giá cá nhân.", "Không có ngoại lệ."),

        ("UC-06: Nhận AI recommendation", "Người dùng, AI", "Nhận giải pháp cụ thể từ AI để tối ưu hóa món ăn.",
         "Hệ thống gửi ngữ cảnh sang AI Service -> AI tạo lời giải thích và gợi ý gia giảm nguyên liệu -> Hiển thị trên UI.",
         "Bấm 'Tạo khuyến nghị khác' để nhận thêm gợi ý ẩm thực.", "AI lỗi; hiển thị thông điệp dự phòng và giữ nguyên số liệu định lượng."),

        ("UC-07: Lưu recipe", "Người dùng", "Lưu công thức và phân tích vào danh sách yêu thích.",
         "Nhấn 'Lưu món ăn' -> Đóng gói dữ liệu -> Lưu vào database cá nhân -> Nút chuyển sang 'Đã lưu'.",
         "Nhấn lại để hủy lưu công thức.", "Lỗi lưu trữ; thông báo thử lại sau."),

        ("UC-08: Xem lịch sử", "Người dùng", "Tra cứu lại các món ăn đã từng phân tích trước đây.",
         "Mở tab Lịch sử -> Hiển thị danh sách sắp xếp theo ngày -> Chọn một món để xem lại toàn bộ báo cáo chi tiết.",
         "Tìm kiếm theo từ khóa tên món hoặc xóa lịch sử cũ.", "Lịch sử trống; hiển thị hướng dẫn phân tích món đầu tiên."),

        ("UC-09: Export dữ liệu", "Người dùng", "Tải dữ liệu phân tích về máy tính cá nhân.",
         "Bấm 'Xuất dữ liệu' -> Chọn JSON hoặc CSV -> Hệ thống tạo file chuẩn UTF-8 -> Trình duyệt tải về máy.",
         "Chọn xuất toàn bộ lịch sử thành một file tổng hợp.", "Trình duyệt chặn tải; yêu cầu cấp quyền hợp lệ.")
    ]

    for code, actor, goal, main_f, alt_f, exc_f in uc_part2:
        add_heading_2(doc, code)
        add_paragraph(doc, actor, bold_prefix="Tác nhân: ")
        add_paragraph(doc, goal, bold_prefix="Mục tiêu: ")
        add_paragraph(doc, main_f, bold_prefix="Luồng sự kiện chính: ")
        add_paragraph(doc, alt_f, bold_prefix="Luồng thay thế: ")
        add_paragraph(doc, exc_f, bold_prefix="Luồng ngoại lệ: ")

    doc.add_page_break()

    # =========================================================================
    # TRANG 12: CHƯƠNG 12 - ĐẶC TẢ DỮ LIỆU VÀO / RA (INPUT / OUTPUT)
    # =========================================================================
    add_heading_1(doc, "CHƯƠNG 12 — ĐẶC TẢ DỮ LIỆU VÀO / RA (INPUT / OUTPUT)")
    add_paragraph(doc, "Minh họa cấu trúc dữ liệu trao đổi giữa các thành phần trong hệ thống:")

    add_heading_2(doc, "12.1. Input từ Website & Input từ Macros Calculator")
    add_code_block(doc, """// [INPUT 1: Website Recipe DOM]
{
  "source_url": "https://recipes.org/grilled-chicken",
  "page_title": "Ức gà nướng thảo mộc mềm mọng",
  "raw_servings": "4 servings",
  "raw_ingredients": ["500g ức gà phi lê", "2 muỗng canh dầu ô liu", "1 thìa cà phê bột tỏi"]
}

// [INPUT 2: User Nutrition Profile từ Macros Calculator]
{
  "user_profile": {"user_id": "usr_982", "fitness_goal": "fat_loss"},
  "daily_target": {"target_calories": 2100, "target_protein_g": 160, "target_carbs_g": 210, "target_fat_g": 58}
}""")

    add_heading_2(doc, "12.2. Input từ Nutrition Provider & Output tổng hợp hệ thống")
    add_code_block(doc, """// [INPUT 3: Dữ liệu tra cứu chuẩn trên 100g thực phẩm]
{
  "matched_foods": [
    {"query": "ức gà", "name": "Chicken breast", "calories": 120, "protein": 22.5, "carbs": 0, "fat": 2.6},
    {"query": "dầu ô liu", "name": "Olive oil", "calories": 884, "protein": 0, "carbs": 0, "fat": 100.0}
  ]
}

// [OUTPUT: Kết quả phân tích tổng hợp hiển thị lên tiện ích]
{
  "recipe_summary": {
    "recipe_name": "Ức gà nướng thảo mộc mềm mọng",
    "servings": 4,
    "per_serving": {"calories": 215, "protein_g": 28.5, "carbs_g": 0.8, "fat_g": 7.2}
  },
  "personal_evaluation": {
    "daily_percentage": {"calorie": 10.2, "protein": 17.8, "carbs": 0.4, "fat": 12.4},
    "compatibility_score": 88,
    "compatibility_level": "Rất phù hợp"
  },
  "ai_insights": {
    "explanation": "Món ăn giàu protein nạc và kiểm soát chất béo tốt, rất lý tưởng cho mục tiêu giảm mỡ của bạn.",
    "recommendations": [
      "Kết hợp thêm 150g khoai lang luộc cùng rau xanh để bổ sung tinh bột tốt và chất xơ cho bữa chính.",
      "Có thể giảm bớt 1 muỗng dầu ô liu và dùng bình xịt nếu muốn tiết kiệm calo chất béo sâu hơn."
    ]
  }
}""")

    doc.add_page_break()

    # =========================================================================
    # TRANG 13: CHƯƠNG 13 - KIẾN TRÚC KHÁI NIỆM & KẾT LUẬN
    # =========================================================================
    add_heading_1(doc, "CHƯƠNG 13 — KIẾN TRÚC KHÁI NIỆM HỆ THỐNG")
    add_paragraph(doc, "Hệ thống được thiết kế theo mô hình kiến trúc phân tầng chuẩn doanh nghiệp (Enterprise Layered Architecture), phân định ranh giới trách nhiệm rõ ràng giữa lớp giao diện trình duyệt, lớp ứng dụng điều phối, dịch vụ AI / API mở rộng và nền tảng dữ liệu cốt lõi Macros Calculator:")

    add_code_block(doc, """┌─────────────────────────────────────┐
│        PRESENTATION LAYER           │
│                                     │
│       Chrome Browser Extension      │
│  - Recipe detection                 │
│  - Nutrition panel                  │
│  - User interaction                 │
└──────────────────┬──────────────────┘
                   │
                   ▼
┌─────────────────────────────────────┐
│          APPLICATION LAYER          │
│                                     │
│   Recipe Analysis                   │
│   Nutrition Analysis                │
│   Personal Compatibility            │
│   Export                            │
└─────────────┬──────────────┬────────┘
              │              │
              ▼              ▼
┌───────────────────┐   ┌──────────────────┐
│    AI SERVICE     │   │  NUTRITION API   │
│                   │   │                  │
│ Ingredient        │   │ Food data        │
│ extraction        │   │ Calories         │
│ Normalization     │   │ Protein          │
│ Recommendation    │   │ Carbs/Fat        │
└───────────────────┘   └────────┬─────────┘
                                 │
                                 ▼
                        ┌──────────────────┐
                        │ MACROS CALCULATOR│
                        │                  │
                        │ User Profile     │
                        │ Goals            │
                        │ Macro Targets    │
                        │ Meal data        │
                        └──────────────────┘""")

    add_heading_2(doc, "13.1. Phân định vai trò & trách nhiệm các phân tầng")
    t_arch = doc.add_table(rows=6, cols=3)
    t_arch.rows[0].cells[0].paragraphs[0].text = "Tầng kiến trúc (Layer)"
    t_arch.rows[0].cells[1].paragraphs[0].text = "Thành phần (Component)"
    t_arch.rows[0].cells[2].paragraphs[0].text = "Trách nhiệm cốt lõi (Key Responsibilities)"

    arch_layers = [
        ("Presentation Layer", "Chrome Browser Extension", "• Recipe detection: Quét DOM/Schema.org phát hiện công thức nấu ăn.\n• Nutrition panel: Hiển thị bảng dinh dưỡng, % ngân sách và điểm số phù hợp.\n• User interaction: Tương tác người dùng (điều chỉnh khẩu phần, xem gợi ý AI, lưu/xuất)."),
        ("Application Layer", "Backend Orchestrator", "• Recipe Analysis: Điều phối luồng xử lý và tiền xử lý công thức.\n• Nutrition Analysis: Tính toán số học xác định 100% Calo/Macros theo khẩu phần.\n• Personal Compatibility: Đối soát hồ sơ người dùng & chấm điểm phù hợp (0-100).\n• Export: Xuất báo cáo dinh dưỡng (JSON/CSV) và đồng bộ nhật ký bữa ăn."),
        ("AI Service", "LLM Reasoning Engine", "• Ingredient extraction: Bóc tách thực thể nguyên liệu phi cấu trúc (AI fallback).\n• Normalization: Chuẩn hóa tên thực phẩm về danh mục chuẩn, quy đổi đơn vị sang hệ mét.\n• Recommendation: Diễn giải ý nghĩa dinh dưỡng và sinh đề xuất thay thế nguyên liệu."),
        ("Nutrition API", "Food Data Provider", "• Food data: Tra cứu cơ sở dữ liệu thực phẩm tiêu chuẩn (USDA FoodData Central).\n• Calories, Protein, Carbs, Fat: Cung cấp định lượng vi chất & đa lượng chuẩn trên 100g."),
        ("Macros Calculator", "Open-Source Core Platform", "• User Profile: Quản lý hồ sơ cá nhân (tuổi, giới tính, chiều cao, cân nặng, tỷ lệ mỡ).\n• Goals: Thiết lập mục tiêu thể chất (tăng cơ, giảm mỡ, giữ cân).\n• Macro Targets: Tính toán BMR/TDEE và tỷ lệ macros theo công thức khoa học.\n• Meal data: Lưu trữ lịch sử dinh dưỡng và nhật ký bữa ăn hàng ngày.")
    ]

    for idx, (col1, col2, col3) in enumerate(arch_layers):
        r = t_arch.rows[idx+1]
        r.cells[0].paragraphs[0].text = col1
        r.cells[1].paragraphs[0].text = col2
        r.cells[2].paragraphs[0].text = col3

    format_table(t_arch, header_bg="1E3A8A", alt_bg="F8FAFC")

    add_heading_2(doc, "13.2. Luồng dữ liệu và tương tác liên tầng (5 bước)")
    add_bullet(doc, "Extension / Backend đọc User Profile, mục tiêu calo và tỷ lệ phân bổ macros từ Macros Calculator Platform.", bold_prefix="Bước 1 (Đồng bộ Profile & Goals): ")
    add_bullet(doc, "Presentation Layer quét DOM trang web để bóc tách Recipe. Dữ liệu thô chuyển về Application Layer; nếu bài viết phi cấu trúc, AI Service sẽ trích xuất (Ingredient extraction) và chuẩn hóa (Normalization).", bold_prefix="Bước 2 (Trích xuất & Chuẩn hóa): ")
    add_bullet(doc, "Application Layer tra cứu Nutrition API để lấy định lượng chuẩn trên 100g, sau đó tính toán số học xác định 100% tổng Calo/Protein/Carbs/Fat theo khẩu phần (Nutrition Analysis).", bold_prefix="Bước 3 (Định lượng dinh dưỡng): ")
    add_bullet(doc, "Application Layer đối chiếu với mục tiêu cá nhân để chấm điểm (0-100) qua Personal Compatibility, đồng thời AI Service sinh phân tích ngữ nghĩa và gợi ý tối ưu món ăn (Recommendation).", bold_prefix="Bước 4 (Đánh giá tương thích & AI): ")
    add_bullet(doc, "Kết quả phân tích trực quan được trả về hiển thị trên Nutrition panel của Extension; người dùng có thể Export báo cáo hoặc đồng bộ trực tiếp vào Meal data của Macros Calculator.", bold_prefix="Bước 5 (Trình diễn & Ghi nhận Meal Log): ")

    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    add_paragraph(doc, "Bản Đặc tả Yêu cầu Hệ thống Rút gọn (Executive Edition) này cô đọng toàn bộ 13 chương trọng tâm, phân định rõ ràng giữa logic xác định và trí tuệ nhân tạo, đóng vai trò bản tham chiếu kỹ thuật và nghiệp vụ chuẩn xác cho hội đồng báo cáo đồ án.", bold_prefix="KẾT LUẬN & NGHIỆM THU: ", italic=True)

    # Output paths
    out_dir = r"d:\Desktop\Năm 5-kì 1\Công nghệ phát triển ứng dụng doanh nghiệp\AI-Nutrition-Assistant\docs"
    out_path_1 = os.path.join(out_dir, "SRS_Dac_Ta_Yeu_Cau_He_Thong_Rut_Gon.docx")
    out_path_2 = r"d:\Desktop\Năm 5-kì 1\Công nghệ phát triển ứng dụng doanh nghiệp\SRS_Dac_Ta_Yeu_Cau_He_Thong_Rut_Gon.docx"

    doc.save(out_path_1)
    doc.save(out_path_2)
    print("SUCCESS: Compact SRS docx generated successfully.")

if __name__ == "__main__":
    build_compact_srs()
