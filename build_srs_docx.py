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

def set_cell_margins(cell, top=100, bottom=100, left=140, right=140):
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
    h.paragraph_format.space_before = Pt(16)
    h.paragraph_format.space_after = Pt(6)
    h.paragraph_format.keep_with_next = True
    r = h.add_run(text)
    r.bold = True
    r.font.size = Pt(14)
    r.font.color.rgb = RGBColor(30, 58, 138) # Deep Blue
    return h

def add_heading_2(doc, text):
    h = doc.add_paragraph()
    h.paragraph_format.space_before = Pt(12)
    h.paragraph_format.space_after = Pt(4)
    h.paragraph_format.keep_with_next = True
    r = h.add_run(text)
    r.bold = True
    r.font.size = Pt(12)
    r.font.color.rgb = RGBColor(15, 118, 110) # Teal
    return h

def add_heading_3(doc, text):
    h = doc.add_paragraph()
    h.paragraph_format.space_before = Pt(8)
    h.paragraph_format.space_after = Pt(2)
    h.paragraph_format.keep_with_next = True
    r = h.add_run(text)
    r.bold = True
    r.font.size = Pt(11)
    r.font.color.rgb = RGBColor(51, 65, 85) # Slate
    return h

def add_paragraph(doc, text, bold_prefix=None, italic=False, space_after=4):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        r_pre.bold = True
        r_pre.font.color.rgb = RGBColor(15, 23, 42)
        r_pre.font.size = Pt(10.5)
    r = p.add_run(text)
    r.font.size = Pt(10.5)
    r.font.color.rgb = RGBColor(30, 41, 59)
    if italic:
        r.italic = True
    return p

def add_bullet(doc, text, bold_prefix=None):
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        r_pre.bold = True
        r_pre.font.color.rgb = RGBColor(15, 23, 42)
        r_pre.font.size = Pt(10)
    r = p.add_run(text)
    r.font.size = Pt(10)
    r.font.color.rgb = RGBColor(51, 65, 85)
    return p

def add_code_block(doc, text):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table.rows[0].cells[0]
    set_cell_background(cell, "F8FAFC")
    set_cell_margins(cell, 80, 80, 120, 120)
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.05
    r = p.add_run(text)
    r.font.name = "Consolas"
    r.font.size = Pt(8.5)
    r.font.color.rgb = RGBColor(30, 41, 59)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)

def format_table(table, header_bg="1E3A8A", alt_bg="F8FAFC"):
    for col_idx, cell in enumerate(table.rows[0].cells):
        set_cell_background(cell, header_bg)
        set_cell_margins(cell, 80, 80, 100, 100)
        for p in cell.paragraphs:
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            for run in p.runs:
                run.bold = True
                run.font.size = Pt(9.5)
                run.font.color.rgb = RGBColor(255, 255, 255)
    for r_idx in range(1, len(table.rows)):
        row = table.rows[r_idx]
        bg = alt_bg if r_idx % 2 == 1 else "FFFFFF"
        for cell in row.cells:
            set_cell_background(cell, bg)
            set_cell_margins(cell, 60, 60, 100, 100)
            for p in cell.paragraphs:
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                for run in p.runs:
                    run.font.size = Pt(9.5)
                    run.font.color.rgb = RGBColor(30, 41, 59)

def build_srs():
    doc = docx.Document()

    # Margin 1 inch (2.54 cm)
    for section in doc.sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)

    # Set normal font
    style_normal = doc.styles['Normal']
    font = style_normal.font
    font.name = 'Calibri'
    font.size = Pt(10.5)
    font.color.rgb = RGBColor(30, 41, 59)

    # =========================================================================
    # TRANG BÌA & TIÊU ĐỀ
    # =========================================================================
    p_meta = doc.add_paragraph()
    p_meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_uni = p_meta.add_run("BÁO CÁO HỌC PHẦN: CÔNG NGHỆ PHÁT TRIỂN ỨNG DỤNG DOANH NGHIỆP\n")
    r_uni.bold = True
    r_uni.font.size = Pt(12)
    r_uni.font.color.rgb = RGBColor(100, 116, 139)

    r_doc = p_meta.add_run("ĐẶC TẢ YÊU CẦU HỆ THỐNG (SRS)\nSOFTWARE REQUIREMENTS SPECIFICATION\n")
    r_doc.bold = True
    r_doc.font.size = Pt(15)
    r_doc.font.color.rgb = RGBColor(30, 58, 138)

    p_div = doc.add_paragraph()
    p_div.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_line = p_div.add_run("―" * 38)
    r_line.font.color.rgb = RGBColor(13, 148, 136)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_title = p_title.add_run("TÍCH HỢP AI VÀO TIỆN ÍCH TRÌNH DUYỆT ĐỂ PHÂN TÍCH DINH DƯỠNG VÀ ĐÁNH GIÁ MỨC ĐỘ PHÙ HỢP CỦA CÔNG THỨC MÓN ĂN ĐỐI VỚI TỪNG NGƯỜI DÙNG\n")
    r_title.bold = True
    r_title.font.size = Pt(16)
    r_title.font.color.rgb = RGBColor(30, 58, 138)

    r_eng = p_title.add_run("Tên tiếng Anh đề xuất: AI Personalized Nutrition & Recipe Assistant")
    r_eng.italic = True
    r_eng.font.size = Pt(11)
    r_eng.font.color.rgb = RGBColor(15, 118, 110)

    doc.add_paragraph().paragraph_format.space_after = Pt(8)

    # Info table
    t_meta = doc.add_table(rows=5, cols=2)
    t_meta.alignment = WD_TABLE_ALIGNMENT.CENTER
    meta_data = [
        ("Nền tảng mã nguồn mở (Open Source):", "Macros Calculator (Hồ sơ người dùng, BMR/TDEE & Macro Target)"),
        ("Thành phần tiện ích (Extension):", "Browser Extension chuẩn Manifest V3 trên nền tảng Chromium"),
        ("Thành phần Trí tuệ nhân tạo (AI):", "Trích xuất fallback, chuẩn hóa nguyên liệu và sinh giải thích/khuyến nghị"),
        ("Nguồn dữ liệu thực phẩm (Nutrition Provider):", "Dữ liệu tra cứu dinh dưỡng tiêu chuẩn (Calories, Protein, Carbs, Fat)"),
        ("Mục tiêu tài liệu:", "Đặc tả yêu cầu phần mềm (SRS) phục vụ báo cáo và nghiệm thu đề tài")
    ]
    for idx, (k, v) in enumerate(meta_data):
        row = t_meta.rows[idx]
        row.cells[0].paragraphs[0].add_run(k).bold = True
        row.cells[1].paragraphs[0].add_run(v)
    format_table(t_meta, header_bg="1E3A8A", alt_bg="F1F5F9")
    # Turn first row to regular styling since it's an info card, not column header
    for c in t_meta.rows[0].cells:
        set_cell_background(c, "F1F5F9")
        for p in c.paragraphs:
            for r in p.runs:
                r.font.color.rgb = RGBColor(30, 41, 59)

    doc.add_page_break()

    # =========================================================================
    # MỤC LỤC TỔNG QUAN
    # =========================================================================
    add_heading_1(doc, "MỤC LỤC TÀI LIỆU ĐẶC TẢ")
    toc_items = [
        "Chương 1 — Giới thiệu",
        "Chương 2 — Mô tả bài toán",
        "Chương 3 — Phạm vi đề tài (In-Scope & Out-of-Scope)",
        "Chương 4 — Các tác nhân của hệ thống (Actors)",
        "Chương 5 — Mô tả quy trình nghiệp vụ tổng thể",
        "Chương 6 — Yêu cầu chức năng (FR-01 đến FR-20)",
        "Chương 7 — Chi tiết cá nhân hóa (Personalization & Compatibility)",
        "Chương 8 — Yêu cầu trí tuệ nhân tạo (AI-01 đến AI-05)",
        "Chương 9 — Yêu cầu dữ liệu & Bảng luân chuyển dữ liệu",
        "Chương 10 — Yêu cầu phi chức năng (NFR-01 đến NFR-10)",
        "Chương 11 — Đặc tả Ca sử dụng (UC-01 đến UC-09)",
        "Chương 12 — Đặc tả dữ liệu Vào / Ra (Input / Output Schemas)",
        "Chương 13 — Kiến trúc khái niệm hệ thống"
    ]
    for item in toc_items:
        add_bullet(doc, item)

    doc.add_page_break()

    # =========================================================================
    # CHƯƠNG 1
    # =========================================================================
    add_heading_1(doc, "CHƯƠNG 1 — GIỚI THIỆU")

    add_heading_2(doc, "1.1. Tên đề tài")
    add_paragraph(doc, "Tích hợp AI vào tiện ích trình duyệt để phân tích dinh dưỡng và đánh giá mức độ phù hợp của công thức món ăn đối với từng người dùng.", bold_prefix="Tên tiếng Việt: ")
    add_paragraph(doc, "AI Personalized Nutrition & Recipe Assistant.", bold_prefix="Tên tiếng Anh: ")

    add_heading_2(doc, "1.2. Bối cảnh đề tài")
    add_paragraph(doc, "Trong thời đại số hóa, việc theo dõi chế độ dinh dưỡng và sức khỏe cá nhân đã trở thành nhu cầu thiết yếu của đông đảo người dùng. Internet hiện là kho tàng khổng lồ chứa hàng triệu công thức nấu ăn được chia sẻ qua các trang blog ẩm thực, diễn đàn nấu ăn và cổng thông tin điện tử. Tuy nhiên, các công thức này phần lớn chỉ tập trung vào khía cạnh vị giác, cách chế biến và nguyên liệu mà thiếu vắng các thông số dinh dưỡng định lượng chính xác.")
    add_paragraph(doc, "Đề tài được xây dựng nhằm giải quyết khoảng trống này bằng cách kết hợp nền tảng quản lý dinh dưỡng mã nguồn mở (Macros Calculator) với tiện ích mở rộng trình duyệt (Browser Extension) và các năng lực xử lý ngôn ngữ tự nhiên từ trí tuệ nhân tạo (AI), tạo nên một công cụ đồng hành thông minh cho người dùng ngay tại thời điểm lướt web.")

    add_heading_2(doc, "1.3. Lý do thực hiện")
    add_bullet(doc, "Hiện nay, để đánh giá một món ăn trên web có phù hợp với chế độ ăn kiêng hay không, người dùng phải sao chép từng thành phần, mở ứng dụng đếm calo, nhập trọng lượng ước lượng và đối chiếu thủ công với chỉ tiêu cá nhân. Quy trình này gây mất nhiều thời gian và làm gián đoạn trải nghiệm duyệt web.", bold_prefix="Sự gián đoạn trải nghiệm người dùng: ")
    add_bullet(doc, "Mỗi trang web có một định dạng hiển thị công thức riêng, sử dụng nhiều đơn vị ước lượng mang tính địa phương (chén, bát, muỗng, lát, quả) và văn phong tự do khiến các công cụ tra cứu tự động truyền thống không thể xử lý chính xác.", bold_prefix="Tính phi cấu trúc của dữ liệu công thức trực tuyến: ")
    add_bullet(doc, "Một công thức có thể rất tốt cho người tập gym muốn tăng cơ nhưng lại hoàn toàn bất lợi cho người đang thâm hụt calo để giảm cân. Nhu cầu định lượng và đánh giá cá nhân hóa theo mục tiêu thể chất là thực sự cấp thiết.", bold_prefix="Sự thiếu vắng đánh giá cá nhân hóa: ")

    add_heading_2(doc, "1.4. Vấn đề cần giải quyết")
    add_paragraph(doc, "Hệ thống tập trung giải quyết bài toán cốt lõi: Làm thế nào để tự động trích xuất, phân tích và lượng hóa giá trị dinh dưỡng của một công thức món ăn bất kỳ trên trình duyệt web, từ đó đối soát với hồ sơ dinh dưỡng của người dùng cụ thể để đưa ra điểm số tương thích và khuyến nghị điều chỉnh phù hợp?", italic=True)

    add_heading_2(doc, "1.5. Mục tiêu hệ thống")
    add_bullet(doc, "Xây dựng tiện ích mở rộng trên nền tảng Chromium (Google Chrome, Edge) có khả năng kích hoạt tức thời tại trang web công thức.")
    add_bullet(doc, "Tự động phát hiện và bóc tách dữ liệu công thức (tên món, khẩu phần, nguyên liệu) mà không đòi hỏi người dùng nhập liệu thủ công.")
    add_bullet(doc, "Đồng bộ thông suốt hồ sơ thể chất và chỉ tiêu dinh dưỡng cá nhân từ nền tảng mã nguồn mở Macros Calculator.")
    add_bullet(doc, "Tính toán định lượng chuẩn xác các chỉ số Calo, Protein, Carbs, Fat từ cơ sở dữ liệu dinh dưỡng tiêu chuẩn.")
    add_bullet(doc, "Xây dựng thang điểm tương thích (Personal Compatibility Score: 0 - 100) bằng thuật toán xác định khách quan.")
    add_bullet(doc, "Ứng dụng AI để sinh lời giải thích ngữ nghĩa và khuyến nghị tối ưu hóa món ăn mang tính cá nhân hóa cao.")

    add_heading_2(doc, "1.6. Đối tượng sử dụng")
    add_bullet(doc, "Người thực hiện chế độ ăn kiểm soát trọng lượng (giảm cân, siết mỡ, tăng cân).")
    add_bullet(doc, "Người tập luyện thể thao, gym/fitness cần theo dõi chặt chẽ tỷ lệ dưỡng chất đa lượng (Macro ratio).")
    add_bullet(doc, "Người có thói quen tự nấu ăn tại nhà và muốn ăn uống lành mạnh, khoa học.")
    add_bullet(doc, "Người dùng phổ thông quan tâm tới thành phần năng lượng trong khẩu phần ăn hàng ngày.")

    add_heading_2(doc, "1.7. Phạm vi hệ thống")
    add_paragraph(doc, "Hệ thống bao gồm: Tiện ích mở rộng trình duyệt Chromium Manifest V3, cơ chế xác thực và đồng bộ hồ sơ Macros Calculator, bộ bóc tách và chuẩn hóa nguyên liệu (DOM/AI Fallback), cơ chế tính toán số học xác định, thuật toán chấm điểm tương thích cá nhân, dịch vụ AI sinh lời khuyên và các chức năng lưu trữ lịch sử, xuất dữ liệu JSON/CSV.")

    add_heading_2(doc, "1.8. Giới hạn hệ thống")
    add_paragraph(doc, "Hệ thống cung cấp thông tin và hỗ trợ định hướng dinh dưỡng tổng quát, hoàn toàn không thay thế phác đồ điều trị y tế. Hệ thống không hỗ trợ nhận diện món ăn từ camera thời gian thực, không nhận diện menu nhà hàng dạng ảnh chụp nghiêng mờ, và không tự huấn luyện mô hình ngôn ngữ lớn từ đầu.")

    # =========================================================================
    # CHƯƠNG 2
    # =========================================================================
    add_heading_1(doc, "CHƯƠNG 2 — MÔ TẢ BÀI TOÁN")
    add_paragraph(doc, "Khi người dùng tìm kiếm công thức nấu ăn trên Internet, họ phải đối mặt với chuỗi bất cập kéo dài:")
    add_bullet(doc, "Hầu hết các bài viết blog ẩm thực cá nhân chỉ mô tả cách nấu ngon mà không ghi rõ lượng năng lượng cung cấp.", bold_prefix="Không biết chính xác Calories: ")
    add_bullet(doc, "Rất hiếm website phân tách rõ hàm lượng Protein, Carbohydrates và Total Fat cho từng khẩu phần.", bold_prefix="Khó xác định Protein/Carbs/Fat: ")
    add_bullet(doc, "Để biết sơ bộ dinh dưỡng, người dùng phải tự tra cứu từng dòng nguyên liệu và dùng máy tính cộng dồn, tốn nhiều công sức.", bold_prefix="Phải tự tính toán thủ công: ")
    add_bullet(doc, "Một món ăn 600 kcal có thể tốt cho người này nhưng phá vỡ kế hoạch giảm mỡ của người khác.", bold_prefix="Không biết mức độ phù hợp với mục tiêu cá nhân: ")
    add_bullet(doc, "Mỗi trang web xây dựng cấu trúc HTML và hiển thị nội dung khác nhau, không có khuôn mẫu chung thống nhất.", bold_prefix="Cấu trúc recipe phân tán và không đồng nhất: ")
    add_bullet(doc, "Tên nguyên liệu sử dụng từ ngữ địa phương hoặc tiếp thị ('thịt đùi heo tươi ngon', 'nước tương thượng hạng'), đơn vị dùng thìa, muỗng, chén gây khó khăn cho việc tra cứu cơ sở dữ liệu.", bold_prefix="Tên nguyên liệu và đơn vị đo lường tự do: ")

    add_paragraph(doc, "Tóm lại, bài toán nghiệp vụ đặt ra là: “Làm thế nào để hệ thống tự động hiểu một công thức trực tuyến và đánh giá nó dựa trên nhu cầu dinh dưỡng cá nhân của từng người dùng?”")

    # =========================================================================
    # CHƯƠNG 3
    # =========================================================================
    add_heading_1(doc, "CHƯƠNG 3 — PHẠM VI ĐỀ TÀI")

    add_heading_2(doc, "3.1. Trong phạm vi đề tài (In-Scope - MVP)")
    in_scope_items = [
        "Xây dựng tiện ích mở rộng Browser Extension trên nền tảng trình duyệt Chromium (Manifest V3).",
        "Chức năng đăng nhập và quản lý phiên làm việc người dùng an toàn.",
        "Đồng bộ hồ sơ dinh dưỡng người dùng từ nền tảng mở Macros Calculator.",
        "Tự động phát hiện vùng công thức món ăn trên các trang web ẩm thực.",
        "Trích xuất thông tin công thức gồm tên món, khẩu phần, danh sách nguyên liệu.",
        "Chuẩn hóa tên thực phẩm và đơn vị đo lường sang hệ mét (gram/ml) có sự hỗ trợ của AI.",
        "Tra cứu dữ liệu dinh dưỡng từ nguồn cung cấp dữ liệu thực phẩm tiêu chuẩn.",
        "Tính toán xác định các chỉ số: Tổng Calories, Protein, Carbohydrates, Total Fat.",
        "Tính toán và quy đổi dinh dưỡng theo từng khẩu phần ăn tiêu chuẩn.",
        "Đối soát dinh dưỡng khẩu phần với ngân sách dinh dưỡng mục tiêu của người dùng.",
        "Tính toán điểm số tương thích cá nhân (Personal Compatibility Score: 0 - 100) theo thuật toán số học xác định.",
        "Ứng dụng AI sinh lời giải thích kết quả và khuyến nghị điều chỉnh nguyên liệu cá nhân hóa.",
        "Hiển thị giao diện trực quan tại chỗ trên trình duyệt (Popup hoặc Side Panel).",
        "Lưu trữ công thức đã phân tích vào danh sách cá nhân và xem lại lịch sử.",
        "Xuất dữ liệu phân tích ra định dạng tệp tin JSON và CSV."
    ]
    for item in in_scope_items:
        add_bullet(doc, item)

    add_heading_2(doc, "3.2. Ngoài phạm vi đề tài (Out-of-Scope - Không thuộc MVP)")
    out_scope_items = [
        "Không cung cấp chẩn đoán y khoa, điều trị bệnh lý (tiểu đường, thận, gout) hoặc kê đơn thuốc.",
        "Không cam kết phân tích được 100% tất cả các website trên Internet (loại trừ trang web mã hóa, trang web dạng canvas hoặc trang web chặn bằng tường lửa bảo mật gắt gao).",
        "Không nhận diện món ăn hay ước tính khẩu phần qua camera thời gian thực.",
        "Không nhận diện văn bản menu nhà hàng qua ảnh chụp phức tạp (OCR menu).",
        "Không phát triển trợ lý giao tiếp bằng giọng nói (Voice Assistant).",
        "Không tiến hành huấn luyện mô hình ngôn ngữ lớn (LLM) từ đầu (Pre-training from scratch)."
    ]
    for item in out_scope_items:
        add_bullet(doc, item)

    # =========================================================================
    # CHƯƠNG 4
    # =========================================================================
    add_heading_1(doc, "CHƯƠNG 4 — CÁC TÁC NHÂN CỦA HỆ THỐNG")
    add_paragraph(doc, "Hệ thống bao gồm 5 tác nhân chính tham gia vào quy trình vận hành và xử lý:")

    add_heading_2(doc, "Actor 1: Người dùng (User)")
    add_paragraph(doc, "Là đối tượng trực tiếp thụ hưởng và tương tác với hệ thống. Người dùng thực hiện đăng nhập, xem hồ sơ dinh dưỡng, mở trang web công thức, yêu cầu phân tích, điều chỉnh số lượng khẩu phần, đọc kết quả dinh dưỡng, điểm tương thích, tiếp nhận lời khuyên AI, lưu công thức và xuất dữ liệu.")

    add_heading_2(doc, "Actor 2: Browser Extension")
    add_paragraph(doc, "Đóng vai trò là thành phần giao diện người dùng (UI) trực tiếp trên trình duyệt web và đảm nhiệm việc thu thập nội dung công thức thô từ cấu trúc cây DOM của trang web hiện hành.")

    add_heading_2(doc, "Actor 3: Open-source Nutrition Platform (Macros Calculator)")
    add_paragraph(doc, "Nền tảng quản lý hồ sơ mở cung cấp dịch vụ xác thực tài khoản, lưu trữ thông số thể chất sinh học (tuổi, giới tính, chiều cao, cân nặng, mức vận động) và tính toán mục tiêu dinh dưỡng hàng ngày (Calories, Protein, Carbs, Fat targets).")

    add_heading_2(doc, "Actor 4: Nutrition Data Provider")
    add_paragraph(doc, "Nhà cung cấp dữ liệu dinh dưỡng tiêu chuẩn chịu trách nhiệm nhận tên nguyên liệu đã chuẩn hóa và trả về các chỉ số định lượng năng lượng, chất đạm, tinh bột, chất béo tính trên 100g thực phẩm chuẩn.")

    add_heading_2(doc, "Actor 5: AI Service")
    add_paragraph(doc, "Dịch vụ trí tuệ nhân tạo đóng vai trò động cơ ngôn ngữ và suy luận, cung cấp các năng lực: bóc tách công thức phi cấu trúc dự phòng (Fallback extraction), phân rã chuỗi nguyên liệu, chuẩn hóa tên thực phẩm / đơn vị đo, và sinh lời giải thích cùng khuyến nghị điều chỉnh món ăn cá nhân hóa. AI được xác định là một tác nhân dịch vụ, không phải người dùng.")

    # =========================================================================
    # CHƯƠNG 5
    # =========================================================================
    add_heading_1(doc, "CHƯƠNG 5 — MÔ TẢ QUY TRÌNH NGHIỆP VỤ")
    add_paragraph(doc, "Quy trình nghiệp vụ hoàn chỉnh của hệ thống diễn ra qua các bước tuần tự sau:")

    flow_steps = [
        ("Bước 1: Đăng nhập người dùng", "Người dùng mở tiện ích mở rộng trên trình duyệt và đăng nhập vào tài khoản hệ thống."),
        ("Bước 2: Đồng bộ hồ sơ dinh dưỡng", "Tiện ích kết nối với Macros Calculator để tải về thông số thể chất và mục tiêu dinh dưỡng hiện hành."),
        ("Bước 3: Mở website công thức", "Người dùng duyệt web và truy cập một bài viết hướng dẫn nấu ăn bất kỳ."),
        ("Bước 4: Nhận diện công thức", "Extension tự động kiểm tra cấu trúc trang web để phát hiện sự tồn tại của khối công thức nấu ăn."),
        ("Bước 5: Trích xuất nội dung công thức", "Hệ thống trích xuất tên món, số khẩu phần và danh sách các dòng nguyên liệu thô (kết hợp AI fallback nếu trang web không theo chuẩn Schema)."),
        ("Bước 6: Chuẩn hóa nguyên liệu và đơn vị", "AI Service hỗ trợ phân tích cú pháp để tách biệt tên thực phẩm, định lượng và quy đổi đơn vị đo lường sang gram."),
        ("Bước 7: Tra cứu dữ liệu dinh dưỡng", "Hệ thống truy vấn cơ sở dữ liệu thực phẩm chuẩn để lấy các giá trị Calo, Protein, Carbs, Fat của từng nguyên liệu."),
        ("Bước 8: Tính toán tổng dinh dưỡng", "Hệ thống cộng dồn chính xác toàn bộ năng lượng và các chất đa lượng của toàn bộ món ăn bằng phép tính số học xác định."),
        ("Bước 9: Quy đổi theo khẩu phần (Serving)", "Chia tổng giá trị dinh dưỡng cho số lượng khẩu phần để xác định dinh dưỡng của 1 suất ăn tiêu chuẩn."),
        ("Bước 10: Đối soát với mục tiêu người dùng", "Hệ thống so sánh lượng dinh dưỡng trong 1 khẩu phần với ngân sách bữa ăn chuẩn của người dùng."),
        ("Bước 11: Tính điểm tương thích cá nhân", "Thuật toán hệ thống tính điểm số tương thích (Compatibility Score: 0 - 100) và xác định mức độ phù hợp."),
        ("Bước 12: Sinh giải thích và khuyến nghị AI", "AI Service tiếp nhận kết quả tính toán định lượng và ngữ cảnh mục tiêu của người dùng để viết đoạn giải thích và đề xuất thay thế nguyên liệu."),
        ("Bước 13: Trình bày kết quả trên tiện ích", "Báo cáo phân tích hoàn chỉnh được hiển thị trực tiếp trên giao diện tiện ích của trình duyệt."),
        ("Bước 14: Lưu trữ và xuất dữ liệu", "Người dùng có thể điều chỉnh số lượng khẩu phần, lưu món ăn vào danh mục cá nhân hoặc xuất báo cáo ra file JSON/CSV.")
    ]

    t_flow = doc.add_table(rows=len(flow_steps)+1, cols=2)
    t_flow.rows[0].cells[0].paragraphs[0].text = "Bước nghiệp vụ"
    t_flow.rows[0].cells[1].paragraphs[0].text = "Nội dung thực hiện chi tiết"
    for i, (b, n) in enumerate(flow_steps):
        r = t_flow.rows[i+1]
        r.cells[0].paragraphs[0].text = b
        r.cells[0].paragraphs[0].runs[0].bold = True
        r.cells[1].paragraphs[0].text = n
    format_table(t_flow)

    # =========================================================================
    # CHƯƠNG 6
    # =========================================================================
    add_heading_1(doc, "CHƯƠNG 6 — YÊU CẦU CHỨC NĂNG (FUNCTIONAL REQUIREMENTS)")
    add_paragraph(doc, "Danh mục 20 yêu cầu chức năng cốt lõi của hệ thống được đặc tả chi tiết dưới đây:")

    fr_list = [
        ("FR-01", "Đăng nhập và xác thực người dùng",
         "Đảm bảo hệ thống nhận dạng đúng người dùng để gắn kết với hồ sơ dinh dưỡng tương ứng.",
         "Cho phép người dùng nhập thông tin xác thực hoặc dùng token liên kết với nền tảng Macros Calculator.",
         "Tên đăng nhập/Email và Mật khẩu (hoặc Auth Token).",
         "Gửi yêu cầu xác thực tới API Macros Calculator; lưu phiên làm việc an toàn trên Extension.",
         "Trạng thái đăng nhập thành công kèm User ID, hoặc thông báo lỗi nếu thất bại.",
         "Sai mật khẩu, tài khoản không tồn tại, mất kết nối mạng."),

        ("FR-02", "Xem và đồng bộ hồ sơ dinh dưỡng",
         "Cho phép người dùng theo dõi các thông số thể chất và mục tiêu đang áp dụng.",
         "Lấy dữ liệu hồ sơ từ Macros Calculator và hiển thị trên màn hình cấu hình của Extension.",
         "Phiên đăng nhập hợp lệ của người dùng.",
         "Truy xuất dữ liệu hồ sơ: tuổi, giới tính, chiều cao, cân nặng, mức vận động, mục tiêu thể chất.",
         "Bảng tóm tắt hồ sơ hiển thị đầy đủ các chỉ số của người dùng.",
         "Dữ liệu hồ sơ chưa được thiết lập trên nền tảng gốc."),

        ("FR-03", "Tự động phát hiện công thức món ăn",
         "Xác định trang hiện tại có chứa công thức nấu ăn hay không để kích hoạt tiện ích.",
         "Quét cấu trúc DOM và siêu dữ liệu của tab trình duyệt đang mở.",
         "Cấu trúc DOM và thẻ siêu dữ liệu của tab hiện hành.",
         "Kiểm tra Schema.org Recipe hoặc quét cây DOM tìm từ khóa nguyên liệu, hướng dẫn nấu.",
         "Cờ đánh dấu trang có công thức (hasRecipe: true/false) và vùng DOM chứa công thức.",
         "Trang web dạng bài viết thuần túy không chứa công thức."),

        ("FR-04", "Trích xuất thông tin công thức",
         "Thu thập đầy đủ các thành phần dữ liệu của công thức từ trang web.",
         "Bóc tách tên món, số khẩu phần (servings) và danh sách nguyên liệu thô từ vùng nội dung.",
         "Vùng DOM hoặc khối văn bản chứa công thức.",
         "Trích xuất tên món, số khẩu phần, danh sách nguyên liệu thô (kết hợp AI fallback nếu cần).",
         "Đối tượng dữ liệu công thức thô gồm: Tên món, Servings, Danh sách chuỗi nguyên liệu.",
         "Thiếu thông tin số lượng khẩu phần (mặc định gán bằng 1)."),

        ("FR-05", "Chuẩn hóa nguyên liệu và đơn vị đo",
         "Chuyển đổi ngôn ngữ nguyên liệu tự do thành dạng định lượng có thể tra cứu cơ sở dữ liệu.",
         "Phân tích cú pháp chuỗi nguyên liệu để tách tên thực phẩm, định lượng số học và đơn vị tính.",
         "Danh sách chuỗi nguyên liệu thô từ trang web.",
         "Dùng quy tắc phân tích và AI Service để tách biệt số lượng, đơn vị đo và quy đổi sang gram/ml.",
         "Danh sách nguyên liệu chuẩn: { food_name, quantity, unit, weight_in_grams }.",
         "Nguyên liệu gia vị không xác định khối lượng cụ thể (ước lượng tối thiểu)."),

        ("FR-06", "Tra cứu dữ liệu dinh dưỡng chuẩn",
         "Lấy thông số dinh dưỡng khách quan cho từng nguyên liệu trong công thức.",
         "Truy vấn nguyên liệu đã chuẩn hóa vào cơ sở dữ liệu dinh dưỡng uy tín.",
         "Danh sách tên thực phẩm chuẩn và khối lượng tính bằng gram.",
         "Gửi truy vấn tới Nutrition Data Provider; nhận về chỉ số năng lượng và dưỡng chất trên 100g.",
         "Dữ liệu dinh dưỡng định lượng cho từng nguyên liệu theo khối lượng thực tế sử dụng.",
         "Không tìm thấy thực phẩm -> Tìm nguyên liệu tương đương gần nhất hoặc đánh dấu rõ."),

        ("FR-07", "Tính toán tổng giá trị dinh dưỡng",
         "Xác định tổng lượng năng lượng và dưỡng chất của toàn bộ món ăn nấu ra.",
         "Cộng dồn chỉ số dinh dưỡng từ tất cả các nguyên liệu thành phần bằng phép tính xác định.",
         "Bảng dữ liệu dinh dưỡng của toàn bộ các nguyên liệu thành phần.",
         "Cộng dồn số học: Total Calories, Total Protein, Total Carbs, Total Fat.",
         "Bộ 4 chỉ số dinh dưỡng tổng thể của toàn bộ món ăn.",
         "Một số nguyên liệu thiếu dữ liệu sẽ được hệ thống cảnh báo rõ ràng."),

        ("FR-08", "Tính toán dinh dưỡng theo khẩu phần",
         "Cung cấp thông tin dinh dưỡng của một phần ăn tiêu chuẩn.",
         "Chia tổng giá trị dinh dưỡng của món ăn cho tổng số khẩu phần đã định nghĩa.",
         "Bộ 4 chỉ số dinh dưỡng tổng và số lượng khẩu phần (servings).",
         "Thực hiện phép chia: Serving Nutrition = Total Nutrition / Servings.",
         "Bộ chỉ số dinh dưỡng cho một khẩu phần ăn duy nhất.",
         "Khẩu phần bằng 0 hoặc không hợp lệ -> Mặc định gán bằng 1."),

        ("FR-09", "Truy xuất chỉ tiêu dinh dưỡng cá nhân",
         "Cung cấp cơ sở đối chuẩn để đánh giá mức độ phù hợp của món ăn.",
         "Lấy định mức dinh dưỡng mục tiêu của người dùng đang đăng nhập từ Macros Calculator.",
         "Mã định danh người dùng (User ID).",
         "Truy xuất target_calories, target_protein, target_carbs, target_fat (định mức ngày và bữa).",
         "Đối tượng chỉ tiêu dinh dưỡng mục tiêu của người dùng.",
         "Người dùng chưa cài đặt mục tiêu -> Hướng dẫn thiết lập mục tiêu."),

        ("FR-10", "Đối chiếu công thức với chỉ tiêu cá nhân",
         "Xác định tỷ trọng đóng góp của khẩu phần ăn đối với tổng nhu cầu cả ngày của người dùng.",
         "So sánh các chỉ số dinh dưỡng của 1 khẩu phần với chỉ tiêu ngày của người dùng.",
         "Dinh dưỡng 1 khẩu phần và Bộ chỉ tiêu cá nhân của người dùng.",
         "Tính tỷ lệ phần trăm đóng góp: % Calorie, % Protein, % Carb, % Fat so với nhu cầu ngày.",
         "Bảng tỷ lệ phần trăm đóng góp của món ăn đối với ngân sách dinh dưỡng ngày.",
         "Chỉ tiêu bằng 0 -> Xử lý ngoại lệ an toàn."),

        ("FR-11", "Tính điểm tương thích cá nhân (Compatibility)",
         "Cung cấp con số trực quan duy nhất phản ánh mức độ phù hợp của món ăn với mục tiêu người dùng.",
         "Sử dụng thuật toán trừ điểm độ lệch xác định để tính điểm tương thích từ 0 đến 100.",
         "Dinh dưỡng một khẩu phần món ăn và Bộ chỉ tiêu cá nhân của người dùng.",
         "Thuật toán số học tính toán độ lệch dinh dưỡng, phạt calo thừa, phạt lệch macro theo mục tiêu.",
         "Điểm số tương thích nguyên vẹn (0 - 100) và nhãn xếp loại mức độ phù hợp.",
         "Tính toán hoàn toàn bằng số học xác định, không phụ thuộc vào kết quả sinh của AI."),

        ("FR-12", "Sinh lời giải thích kết quả bằng AI",
         "Giúp người dùng hiểu rõ tại sao món ăn nhận được điểm số tương thích như vậy.",
         "AI Service tiếp nhận số liệu định lượng đã tính và sinh đoạn tóm tắt giải thích khách quan.",
         "Tên món, dinh dưỡng 1 khẩu phần, tỷ lệ phần trăm, điểm tương thích, mục tiêu người dùng.",
         "AI sinh văn bản phân tích các điểm mạnh và điểm cần lưu ý của món ăn bằng tiếng Việt tự nhiên.",
         "Đoạn văn bản giải thích súc tích (3 - 5 câu) hiển thị trên giao diện.",
         "AI Service mất kết nối -> Hiển thị thông báo mẫu dựa trên quy tắc logic cố định."),

        ("FR-13", "Sinh khuyến nghị điều chỉnh bằng AI",
         "Cung cấp giải pháp hành động cụ thể để tối ưu hóa công thức cho mục tiêu người dùng.",
         "AI đề xuất các điều chỉnh khả thi về mặt ẩm thực để công thức phù hợp hơn.",
         "Danh sách nguyên liệu chi tiết, các chỉ số dinh dưỡng mất cân đối, mục tiêu cá nhân.",
         "AI phân tích nguyên liệu gây mất cân bằng và gợi ý thay thế, gia giảm liều lượng thực tế.",
         "Danh sách 2 - 4 gạch đầu dòng khuyến nghị hành động cụ thể, thiết thực.",
         "Công thức đã rất phù hợp -> Đưa ra lời khuyên về cách kết hợp món phụ kèm theo."),

        ("FR-14", "Hiển thị kết quả trực quan trên tiện ích",
         "Truyền tải toàn bộ thông tin đã phân tích tới người dùng một cách rõ ràng, hấp dẫn.",
         "Render giao diện người dùng trực tiếp trên trình duyệt web tại trang hiện hành.",
         "Dữ liệu phân tích hoàn chỉnh (Dinh dưỡng, Điểm tương thích, Giải thích, Khuyến nghị).",
         "Hiển thị thẻ tóm tắt gồm: Huy hiệu điểm số có màu sắc, biểu đồ macros, khối khuyến nghị AI.",
         "Giao diện đồ họa hiển thị trực quan, không làm vỡ cấu trúc của trang web đang xem.",
         "Màn hình nhỏ hoặc xung đột CSS -> Cho phép mở dạng Popup độc lập hoặc Side Panel."),

        ("FR-15", "Lưu trữ công thức đã phân tích",
         "Giúp người dùng ghi nhớ và tra cứu lại các công thức nấu ăn đã tìm hiểu.",
         "Lưu thông tin công thức và kết quả phân tích vào bộ nhớ lưu trữ cá nhân.",
         "Thao tác nhấp nút 'Lưu công thức' từ người dùng.",
         "Đóng gói tên món, URL bài viết gốc, ngày lưu, dinh dưỡng, điểm tương thích và lưu dữ liệu.",
         "Thông báo lưu trữ thành công; món ăn xuất hiện trong danh mục đã lưu.",
         "Công thức đã tồn tại trong danh sách -> Cung cấp tùy chọn cập nhật lại kết quả."),

        ("FR-16", "Xem lại lịch sử các công thức đã phân tích",
         "Cho phép người dùng kiểm tra lại các hoạt động tìm kiếm dinh dưỡng gần đây.",
         "Hiển thị danh sách các món ăn đã được phân tích theo trình tự thời gian.",
         "Thao tác mở tab 'Lịch sử' của người dùng.",
         "Truy xuất và sắp xếp danh sách bản ghi phân tích theo thứ tự mới nhất; hỗ trợ tìm kiếm.",
         "Danh sách trực quan các công thức kèm tóm tắt điểm số tương thích và thời gian thực hiện.",
         "Lịch sử trống -> Hiển thị hướng dẫn phân tích công thức đầu tiên."),

        ("FR-17", "Xuất dữ liệu phân tích ra định dạng JSON",
         "Phục vụ mục đích sao lưu dữ liệu hoặc tích hợp với các hệ thống quản lý dữ liệu khác.",
         "Chuyển đổi dữ liệu phân tích của công thức thành tệp tin có cấu trúc chuẩn JSON.",
         "Thao tác chọn 'Xuất JSON' tại món ăn cụ thể hoặc toàn bộ lịch sử.",
         "Tuần tự hóa đối tượng công thức, dinh dưỡng và khuyến nghị thành chuỗi JSON tiêu chuẩn.",
         "Tệp tin định dạng .json được lưu vào máy tính người dùng.",
         "Trình duyệt chặn quyền tải tệp -> Hiển thị yêu cầu cấp quyền."),

        ("FR-18", "Xuất dữ liệu phân tích ra định dạng CSV",
         "Hỗ trợ người dùng mở bảng dữ liệu dinh dưỡng trên Microsoft Excel hoặc Google Sheets.",
         "Chuyển đổi danh sách nguyên liệu và các chỉ số dinh dưỡng thành tệp bảng phẳng phân tách bằng dấu phẩy.",
         "Thao tác chọn 'Xuất CSV' từ người dùng.",
         "Định dạng bảng các cột dinh dưỡng; mã hóa UTF-8 có BOM để hiển thị tiếng Việt không lỗi font.",
         "Tệp tin định dạng .csv được tải về máy tính.",
         "Tên nguyên liệu chứa dấu phẩy -> Đóng gói trong dấu ngoặc kép an toàn."),

        ("FR-19", "Cập nhật động khi thay đổi số khẩu phần",
         "Cho phép người dùng linh hoạt tính toán khi nấu cho số người ăn khác với công thức gốc.",
         "Khi người dùng thay đổi số lượng khẩu phần, hệ thống tự động tính toán lại các chỉ số tương ứng.",
         "Giá trị khẩu phần mới được người dùng nhập hoặc chọn qua bộ điều khiển.",
         "Nhân tỷ lệ khối lượng nguyên liệu và tính lại tổng dinh dưỡng cho mẻ nấu mới.",
         "Giao diện cập nhật các con số dinh dưỡng tức thì mà không cần phân tích lại từ đầu.",
         "Người dùng nhập số âm hoặc 0 -> Cảnh báo giá trị không hợp lệ (tối thiểu 0.5)."),

        ("FR-20", "Quản lý và xử lý thông báo lỗi",
         "Đảm bảo trải nghiệm người dùng luôn thông suốt, không bị treo hoặc gặp lỗi không rõ nguyên nhân.",
         "Xử lý và hiển thị thông báo lỗi thân thiện khi gặp sự cố kỹ thuật tại bất kỳ khâu nào.",
         "Mã lỗi và ngoại lệ phát sinh từ các tác vụ mạng, phân tích cú pháp hoặc API.",
         "Bắt các mã lỗi cụ thể; chuyển đổi thành thông điệp tiếng Việt dễ hiểu kèm nút hành động thử lại.",
         "Hộp thoại hoặc thanh thông báo trực quan trên giao diện tiện ích.",
         "Lỗi hệ thống nghiêm trọng -> Ghi log ẩn và hiển thị thông báo bảo trì tạm thời.")
    ]

    for item in fr_list:
        code, name, purpose, desc, inp, proc, out, exc = item
        add_heading_2(doc, f"{code} — {name}")
        add_paragraph(doc, purpose, bold_prefix="Mục đích: ")
        add_paragraph(doc, desc, bold_prefix="Mô tả nghiệp vụ: ")
        add_paragraph(doc, inp, bold_prefix="Đầu vào (Input): ")
        add_paragraph(doc, proc, bold_prefix="Xử lý nghiệp vụ: ")
        add_paragraph(doc, out, bold_prefix="Đầu ra (Output): ")
        add_paragraph(doc, exc, bold_prefix="Điều kiện / Ngoại lệ: ")

    # =========================================================================
    # CHƯƠNG 7
    # =========================================================================
    add_heading_1(doc, "CHƯƠNG 7 — CHI TIẾT CÁ NHÂN HÓA (PERSONALIZATION)")
    add_paragraph(doc, "Chức năng cá nhân hóa là trung tâm của đề tài, kết hợp chặt chẽ giữa thông tin dinh dưỡng khách quan của món ăn và hồ sơ mục tiêu riêng biệt của từng người dùng:")
    add_paragraph(doc, "Recipe Nutrition (Dinh dưỡng món ăn) + User Nutrition Target (Mục tiêu cá nhân) = Personalized Analysis (Đánh giá cá nhân hóa)", italic=True)

    add_heading_2(doc, "7.1. Ví dụ tình huống nghiệp vụ thực tế")
    add_paragraph(doc, "Hồ sơ người dùng: Mục tiêu Giảm mỡ (Fat Loss), Năng lượng mục tiêu: 2300 kcal/ngày, Protein mục tiêu: 160g/ngày, Carbs mục tiêu: 230g/ngày, Fat mục tiêu: 60g/ngày.", bold_prefix="Người dùng A: ")
    add_paragraph(doc, "1 Khẩu phần chứa: 550 kcal, 42g Protein, 31g Carbs, 22g Fat.", bold_prefix="Công thức món ăn đang xem: ")
    add_paragraph(doc, "Hệ thống sẽ thực hiện phân tích đối soát:", bold_prefix="Kết quả phân tích: ")
    add_bullet(doc, "Món ăn cung cấp 23.9% tổng lượng calo trong ngày (hoàn toàn nằm trong ngân sách 30% cho một bữa ăn chính).")
    add_bullet(doc, "Món ăn cung cấp tới 26.3% nhu cầu Protein cả ngày với hàm lượng tinh bột thấp (chỉ 31g), rất có lợi cho việc duy trì cơ bắp trong giai đoạn siết mỡ.")
    add_bullet(doc, "Điểm tương thích số học: 82/100 — Đạt xếp loại 'Phù hợp'.")

    add_heading_2(doc, "7.2. Thang đánh giá mức độ phù hợp với người dùng")
    add_paragraph(doc, "Hệ thống sử dụng thang điểm chuẩn từ 0 đến 100 chia thành 5 mức xếp loại trực quan bằng tiếng Việt:")

    t_levels = doc.add_table(rows=6, cols=3)
    t_levels.rows[0].cells[0].paragraphs[0].text = "Khoảng điểm"
    t_levels.rows[0].cells[1].paragraphs[0].text = "Mức độ phù hợp với bạn"
    t_levels.rows[0].cells[2].paragraphs[0].text = "Ý nghĩa định hướng dinh dưỡng"

    levels_data = [
        ("0 – 30", "Không phù hợp", "Món ăn có thành phần mâu thuẫn nghiêm trọng với mục tiêu (quá nhiều calo/chất béo hoặc thiếu hụt hoàn toàn dinh dưỡng cần thiết)."),
        ("31 – 50", "Ít phù hợp", "Món ăn có sự chênh lệch lớn về tỷ lệ năng lượng; chỉ nên dùng với lượng nhỏ hoặc cần thay đổi lớn trong nguyên liệu."),
        ("51 – 70", "Khá phù hợp", "Món ăn chấp nhận được cho bữa ăn thông thường nhưng chưa tối ưu cho mục tiêu cá nhân hiện tại."),
        ("71 – 85", "Phù hợp", "Món ăn đáp ứng tốt tỷ lệ dinh dưỡng của bữa ăn chuẩn; hàm lượng calo và macros nằm trong vùng an toàn."),
        ("86 – 100", "Rất phù hợp", "Món ăn lý tưởng, phân bổ năng lượng và dưỡng chất hài hòa hoàn hảo với mục tiêu và ngân sách dinh dưỡng của bạn.")
    ]
    for idx, (p, l, m) in enumerate(levels_data):
        r = t_levels.rows[idx+1]
        r.cells[0].paragraphs[0].text = p
        r.cells[0].paragraphs[0].runs[0].bold = True
        r.cells[1].paragraphs[0].text = l
        r.cells[1].paragraphs[0].runs[0].bold = True
        r.cells[2].paragraphs[0].text = m
    format_table(t_levels)

    add_heading_2(doc, "7.3. Nguyên tắc phân định vai trò giữa Thuật toán và AI")
    add_paragraph(doc, "Điểm số tương thích (Compatibility Score) bắt buộc phải do thuật toán số học xác định của hệ thống tính toán dựa trên độ lệch định lượng. AI tuyệt đối không can thiệp vào việc gán điểm số này. Vai trò duy nhất của AI trong khâu cá nhân hóa là tiếp nhận điểm số cùng dữ liệu dinh dưỡng để sinh lời giải thích ngữ nghĩa tự nhiên và đề xuất các mẹo điều chỉnh nguyên liệu thực tế.")

    # =========================================================================
    # CHƯƠNG 8
    # =========================================================================
    add_heading_1(doc, "CHƯƠNG 8 — YÊU CẦU TRÍ TUỆ NHÂN TẠO (AI REQUIREMENTS)")
    add_paragraph(doc, "Hệ thống xác định rành mạch 5 yêu cầu ứng dụng trí tuệ nhân tạo (AI-01 đến AI-05):")

    ai_reqs = [
        ("AI-01: Recipe Extraction Fallback", "Bóc tách cấu trúc công thức khi trang web không theo chuẩn vi dữ liệu Schema.org.",
         "Tiếp nhận đoạn văn bản thô trích xuất từ trang web; sử dụng mô hình ngôn ngữ để lọc bỏ nội dung rác (quảng cáo, chuyện bên lề) và trả về đối tượng JSON gồm: Tên món, số khẩu phần, danh sách nguyên liệu."),
        ("AI-02: Ingredient Extraction", "Phân rã chuỗi mô tả nguyên liệu tự do thành các trường dữ liệu.",
         "Phân tích từng dòng nguyên liệu tự do (ví dụ: '2 1/2 cups almond milk, chilled') thành các trường: Định lượng (2.5), Đơn vị tính ('cup'), Tên thực phẩm ('almond milk'), Ghi chú ('chilled')."),
        ("AI-03: Ingredient Normalization", "Chuẩn hóa danh pháp thực phẩm và đơn vị đo lường.",
         "Lược bỏ các từ ngữ tiếp thị dư thừa ('tươi ngon', 'hữu cơ'), ánh xạ tên gọi địa phương về danh pháp thực phẩm cơ sở trong cơ sở dữ liệu dinh dưỡng và quy đổi các đơn vị đo lường thể tích về khối lượng tương đương (gram)."),
        ("AI-04: Personalized Explanation", "Sinh lời giải thích kết quả dinh dưỡng cá nhân hóa.",
         "Dựa trên các con số định lượng đã tính toán và mục tiêu thể chất của người dùng, AI viết đoạn văn giải thích lý do món ăn nhận được điểm số tương thích đó bằng ngôn ngữ tự nhiên, mạch lạc."),
        ("AI-05: Personalized Recommendation", "Đưa ra khuyến nghị điều chỉnh nguyên liệu thực tế.",
         "AI phân tích danh sách nguyên liệu và chỉ ra các thành phần gây mất cân đối; đề xuất giải pháp thay thế nguyên liệu lành mạnh hơn hoặc giảm bớt liều lượng gia vị để tối ưu hóa công thức cho người dùng.")
    ]
    for code, title, desc in ai_reqs:
        add_heading_2(doc, f"{code} — {title}")
        add_paragraph(doc, desc)

    add_heading_2(doc, "8.1. Ràng buộc bất biến của mô hình AI")
    add_paragraph(doc, "AI không trực tiếp quyết định hay suy đoán các giá trị Calories, Protein, Carbs và Fat. Các giá trị này bắt buộc phải xuất phát từ cơ sở dữ liệu dinh dưỡng tiêu chuẩn thông qua các phép toán số học xác định của hệ thống. Điều này ngăn ngừa hoàn toàn hiện tượng ảo giác (hallucination) trong việc định lượng dinh dưỡng.")

    # =========================================================================
    # CHƯƠNG 9
    # =========================================================================
    add_heading_1(doc, "CHƯƠNG 9 — YÊU CẦU DỮ LIỆU")

    add_heading_2(doc, "9.1. Phân loại các nhóm dữ liệu")
    add_paragraph(doc, "User ID, Tuổi, Giới tính, Chiều cao, Cân nặng, Mức độ vận động, Mục tiêu thể chất.", bold_prefix="1. User Data (Dữ liệu người dùng): ")
    add_paragraph(doc, "Calorie target (kcal/ngày), Protein target (g), Carb target (g), Fat target (g).", bold_prefix="2. Nutrition Target (Mục tiêu dinh dưỡng): ")
    add_paragraph(doc, "Tên công thức, URL trang gốc, Danh sách nguyên liệu thô, Định lượng, Đơn vị đo, Số khẩu phần, Hướng dẫn chế biến.", bold_prefix="3. Recipe Data (Dữ liệu công thức): ")
    add_paragraph(doc, "Mã thực phẩm chuẩn, Tên thực phẩm chuẩn hóa, Năng lượng (kcal/100g), Protein (g/100g), Carbs (g/100g), Fat (g/100g).", bold_prefix="4. Nutrition Data (Dữ liệu dinh dưỡng thực phẩm): ")
    add_paragraph(doc, "Tỷ lệ phần trăm đóng góp so với ngày, Điểm số tương thích (0 - 100), Mức độ phù hợp, Lời giải thích AI, Danh sách khuyến nghị AI.", bold_prefix="5. Analysis Data (Dữ liệu phân tích tổng hợp): ")

    add_heading_2(doc, "9.2. Bảng ma trận luân chuyển dữ liệu hệ thống")
    t_data = doc.add_table(rows=6, cols=4)
    t_data.rows[0].cells[0].paragraphs[0].text = "Nhóm dữ liệu"
    t_data.rows[0].cells[1].paragraphs[0].text = "Nguồn cung cấp"
    t_data.rows[0].cells[2].paragraphs[0].text = "Mục đích sử dụng"
    t_data.rows[0].cells[3].paragraphs[0].text = "Đầu ra đại diện"

    matrix_rows = [
        ("User Data", "Macros Calculator Platform", "Định danh và xác định thể trạng sinh học người dùng", "Hồ sơ thể chất cá nhân"),
        ("Nutrition Target", "Macros Calculator Platform", "Làm chuẩn tham chiếu để so sánh và đánh giá món ăn", "Ngân sách Calo & Macros ngày"),
        ("Recipe Data", "Website công thức (Extension + AI)", "Thu thập cấu trúc và thành phần nguyên liệu món ăn", "Đối tượng công thức có cấu trúc"),
        ("Nutrition Data", "Nutrition Data Provider", "Cung cấp chỉ số dinh dưỡng khách quan của thực phẩm", "Bảng tra cứu Calo/Macros thành phần"),
        ("Analysis Data", "Hệ thống xác định + AI Service", "Đưa ra đánh giá toàn diện và hướng dẫn cho người dùng", "Báo cáo dinh dưỡng & Khuyến nghị cá nhân")
    ]
    for idx, (d, s, p, o) in enumerate(matrix_rows):
        r = t_data.rows[idx+1]
        r.cells[0].paragraphs[0].text = d
        r.cells[0].paragraphs[0].runs[0].bold = True
        r.cells[1].paragraphs[0].text = s
        r.cells[2].paragraphs[0].text = p
        r.cells[3].paragraphs[0].text = o
    format_table(t_data)

    # =========================================================================
    # CHƯƠNG 10
    # =========================================================================
    add_heading_1(doc, "CHƯƠNG 10 — YÊU CẦU PHI CHỨC NĂNG (NON-FUNCTIONAL REQUIREMENTS)")
    add_paragraph(doc, "Hệ thống tuân thủ 10 tiêu chuẩn chất lượng và vận hành sau:")

    nfr_list = [
        ("NFR-01: Hiệu năng (Performance)", "Thời gian trích xuất cấu trúc DOM công thức không quá 1.5 giây. Toàn bộ quy trình từ khi nhấn 'Phân tích' đến khi hiển thị kết quả hoàn chỉnh không quá 5 giây trong điều kiện mạng ổn định. Tiện ích không gây giảm tốc độ cuộn trang của trình duyệt."),
        ("NFR-02: Bảo mật (Security)", "Mọi giao tiếp dữ liệu giữa Extension, Middleware, Macros Calculator và các API dịch vụ bắt buộc sử dụng giao thức bảo mật HTTPS/WSS mã hóa TLS 1.3. Khóa phiên và API keys phải được lưu trữ an toàn."),
        ("NFR-03: Riêng tư dữ liệu (Privacy)", "Tuân thủ nguyên tắc tối thiểu hóa dữ liệu: Hệ thống chỉ đọc nội dung trong tab mà người dùng chủ động yêu cầu phân tích, tuyệt đối không theo dõi hay ghi nhận lịch sử duyệt web ở các tab khác."),
        ("NFR-04: Khả năng tương thích (Compatibility)", "Tiện ích tương thích hoàn toàn với nền tảng trình duyệt Chromium (Google Chrome, Microsoft Edge, Brave, Opera) phiên bản 110 trở lên. Giao diện đáp ứng tốt trên các kích cỡ màn hình máy tính phổ biến."),
        ("NFR-05: Độ tin cậy (Reliability)", "Hệ thống duy trì thời gian hoạt động ổn định (Uptime) tối thiểu 99.0%. Tính toán dinh dưỡng dựa trên phép tính xác định đảm bảo độ chính xác toán học 100% đối với các nguyên liệu đã được khớp danh mục."),
        ("NFR-06: Khả năng mở rộng (Scalability)", "Kiến trúc máy chủ trung gian thiết kế theo mô hình Stateless, cho phép mở rộng ngang khi lượng truy cập tăng. Áp dụng cơ chế lưu bộ đệm (Caching) cho các nguyên liệu phổ biến."),
        ("NFR-07: Khả năng sử dụng (Usability)", "Giao diện hiện đại, trực quan, hỗ trợ tiếng Việt hoàn chỉnh. Người dùng nhận được kết quả chỉ với 1 đến 2 lần nhấp chuột. Màu sắc và biểu tượng trực quan, hỗ trợ người dùng có thị lực kém."),
        ("NFR-08: Khả năng bảo trì (Maintainability)", "Mã nguồn phân tách mô-đun rõ ràng giữa tầng thu thập dữ liệu (Content Script), tầng nền (Service Worker) và tầng giao diện (Popup/Side Panel UI). Dễ dàng hoán đổi nhà cung cấp mô hình AI mà không ảnh hưởng tầng khác."),
        ("NFR-09: Khả năng phục hồi khi API lỗi (Fault Tolerance)", "Nếu dịch vụ AI gặp sự cố hoặc vượt hạn mức (Rate Limit), hệ thống vẫn hiển thị đầy đủ bảng dinh dưỡng và điểm tương thích xác định, chỉ tạm ẩn phần lời văn gợi ý kèm thông báo rõ ràng."),
        ("NFR-10: Khả năng kiểm thử (Testability)", "Mọi hàm tính toán số học (tính tổng dinh dưỡng, chia khẩu phần, chấm điểm tương thích) có độ bao phủ kiểm thử đơn vị (Unit Test Coverage) đạt tối thiểu 90%. Có sẵn môi trường giả lập (Mock) cho API dinh dưỡng.")
    ]
    for code, desc in nfr_list:
        add_heading_2(doc, code)
        add_paragraph(doc, desc)

    # =========================================================================
    # CHƯƠNG 11
    # =========================================================================
    add_heading_1(doc, "CHƯƠNG 11 — CA SỬ DỤNG (USE CASES)")
    add_paragraph(doc, "Hệ thống được thiết kế dựa trên 9 Ca sử dụng (Use Case) cốt lõi sau:")

    use_cases = [
        ("UC-01: Đăng nhập", "Người dùng", "Xác thực phiên làm việc để liên kết Extension với tài khoản Macros Calculator.",
         "Người dùng đã cài đặt Extension và có tài khoản Macros Calculator.",
         "1. Mở tiện ích -> 2. Nhập thông tin xác thực -> 3. Hệ thống xác thực qua API -> 4. Nhận token và chuyển sang màn hình chính.",
         "Tự động đồng bộ phiên nếu người dùng đã đăng nhập sẵn trên trang web Macros Calculator cùng trình duyệt.",
         "Sai mật khẩu hoặc mất kết nối; hiển thị thông báo lỗi thân thiện.",
         "Phiên đăng nhập được xác lập, sẵn sàng sử dụng các tính năng cá nhân hóa."),

        ("UC-02: Xem hồ sơ dinh dưỡng", "Người dùng", "Kiểm tra các chỉ số mục tiêu dinh dưỡng đang áp dụng cho việc đánh giá.",
         "Người dùng đã đăng nhập thành công (UC-01).",
         "1. Chọn tab Hồ sơ cá nhân -> 2. Hệ thống gọi dữ liệu từ Macros Calculator -> 3. Hiển thị bảng thể chất và mục tiêu Calo/Macros.",
         "Bấm nút 'Cập nhật' để đồng bộ lại dữ liệu mới nhất từ hệ thống gốc.",
         "Không nạp được dữ liệu mới; hiển thị dữ liệu đã lưu trong bộ đệm (cache) gần nhất.",
         "Người dùng nắm rõ các chỉ tiêu dinh dưỡng cá nhân đang áp dụng."),

        ("UC-03: Phân tích công thức", "Người dùng, Trình duyệt", "Bóc tách và phân tích toàn bộ một công thức đang xem trên trang web.",
         "Người dùng đang mở một tab web có chứa công thức nấu ăn.",
         "1. Nhấn nút 'Phân tích công thức này' -> 2. Extension quét cấu trúc trang -> 3. Trích xuất nguyên liệu -> 4. Chuẩn hóa và tra cứu dinh dưỡng -> 5. Kích hoạt UC-04, UC-05, UC-06 -> 6. Hiển thị kết quả.",
         "Kích hoạt AI Fallback nếu trang web không có cấu trúc Schema.org chuẩn.",
         "Trang web không có công thức; hiển thị thông báo không tìm thấy công thức.",
         "Báo cáo phân tích món ăn được hiển thị đầy đủ trên màn hình tiện ích."),

        ("UC-04: Xem nutrition", "Người dùng", "Nắm bắt chính xác lượng Calo và các chất đa lượng của món ăn.",
         "Công thức đã được phân tích thành công (UC-03).",
         "1. Xem thẻ tổng quan Calo, Protein, Carbs, Fat của 1 khẩu phần -> 2. Xem biểu đồ phân bổ -> 3. Nhấp xem chi tiết từng nguyên liệu thành phần.",
         "Người dùng thay đổi số lượng khẩu phần; số liệu cập nhật tự động.",
         "Không có.",
         "Người dùng hiểu rõ thành phần năng lượng và chất dinh dưỡng của món ăn."),

        ("UC-05: Xem mức độ phù hợp", "Người dùng", "Biết được món ăn có tương thích với mục tiêu cá nhân hay không.",
         "Đã có dữ liệu dinh dưỡng món ăn (UC-04) và hồ sơ mục tiêu người dùng (UC-02).",
         "1. Thuật toán đối soát dữ liệu với mục tiêu ngày -> 2. Tính điểm số (0 - 100) -> 3. Hiển thị huy hiệu điểm số và xếp loại -> 4. Hiển thị thanh tiến độ phần trăm đóng góp.",
         "Chưa đăng nhập -> Nhắc nhở người dùng đăng nhập để xem đánh giá cá nhân.",
         "Không có.",
         "Người dùng nắm được mức độ tương thích định lượng của món ăn với kế hoạch ăn kiêng."),

        ("UC-06: Nhận AI recommendation", "Người dùng, AI Service", "Nhận các giải pháp hành động thiết thực từ AI để tối ưu hóa món ăn.",
         "Đã hoàn thành tính điểm tương thích (UC-05).",
         "1. Gửi ngữ cảnh tới AI Service -> 2. AI sinh lời giải thích (AI-04) -> 3. AI sinh khuyến nghị điều chỉnh (AI-05) -> 4. Hiển thị trực quan trên giao diện.",
         "Bấm nút 'Tạo khuyến nghị khác' để nhận thêm gợi ý ẩm thực phong phú.",
         "AI Service gián đoạn; hiển thị thông báo dự phòng và giữ nguyên các số liệu định lượng khách quan.",
         "Người dùng có được kiến thức cụ thể để tùy biến món ăn lành mạnh hơn."),

        ("UC-07: Lưu recipe", "Người dùng", "Lưu công thức và kết quả phân tích vào danh sách yêu thích cá nhân.",
         "Đã có kết quả phân tích công thức trên màn hình (UC-03).",
         "1. Nhấn nút 'Lưu món ăn' -> 2. Đóng gói dữ liệu -> 3. Lưu vào cơ sở dữ liệu cá nhân -> 4. Chuyển nút sang trạng thái 'Đã lưu'.",
         "Nhấn lại nút 'Đã lưu' để hủy lưu công thức khỏi danh sách.",
         "Lỗi lưu trữ; hiển thị thông báo thử lại sau.",
         "Công thức được đưa vào danh mục quản lý cá nhân của người dùng."),

        ("UC-08: Xem lịch sử", "Người dùng", "Tra cứu lại các món ăn đã từng được tiện ích phân tích trước đây.",
         "Người dùng đã đăng nhập hệ thống.",
         "1. Chuyển sang tab 'Lịch sử' -> 2. Hệ thống tải danh sách món đã phân tích -> 3. Chọn một món cụ thể để xem lại toàn bộ báo cáo chi tiết.",
         "Tìm kiếm món theo từ khóa hoặc xóa bớt lịch sử phân tích cũ.",
         "Danh sách trống; hiển thị thông báo hướng dẫn phân tích công thức đầu tiên.",
         "Người dùng xem lại được thông tin phân tích cũ mà không cần duyệt lại trang web gốc."),

        ("UC-09: Export dữ liệu", "Người dùng", "Tải dữ liệu phân tích về máy tính dưới dạng tệp tin chuẩn.",
         "Người dùng đang ở màn hình chi tiết món ăn hoặc màn hình lịch sử.",
         "1. Nhấn nút 'Xuất dữ liệu' -> 2. Chọn định dạng (JSON hoặc CSV) -> 3. Hệ thống tạo cấu trúc tệp tin -> 4. Trình duyệt tải tệp về máy tính.",
         "Chọn xuất toàn bộ lịch sử thành một tệp tổng hợp duy nhất.",
         "Trình duyệt chặn quyền tải file; hiển thị hướng dẫn cấp quyền.",
         "Tệp tin dữ liệu (.json hoặc .csv) được lưu trữ thành công trên máy tính người dùng.")
    ]

    for uc in use_cases:
        code, actor, goal, pre, main_flow, alt_flow, exc_flow, post = uc
        add_heading_2(doc, code)
        add_paragraph(doc, actor, bold_prefix="Tác nhân chính (Actor): ")
        add_paragraph(doc, goal, bold_prefix="Mục tiêu: ")
        add_paragraph(doc, pre, bold_prefix="Điều kiện tiên quyết: ")
        add_paragraph(doc, main_flow, bold_prefix="Luồng sự kiện chính: ")
        add_paragraph(doc, alt_flow, bold_prefix="Luồng thay thế: ")
        add_paragraph(doc, exc_flow, bold_prefix="Luồng ngoại lệ: ")
        add_paragraph(doc, post, bold_prefix="Kết quả sau thực hiện: ")

    # =========================================================================
    # CHƯƠNG 12
    # =========================================================================
    add_heading_1(doc, "CHƯƠNG 12 — ĐẶC TẢ DỮ LIỆU VÀO / RA (INPUT / OUTPUT)")
    add_paragraph(doc, "Đặc tả cấu trúc dữ liệu minh họa giữa các thành phần của hệ thống:")

    add_heading_2(doc, "12.1. Dữ liệu đầu vào từ trang web (Recipe Input)")
    add_code_block(doc, """{
  "source_url": "https://example-recipes.com/healthy-grilled-chicken",
  "page_title": "Ức gà nướng thảo mộc mềm mọng nước",
  "raw_servings": "4 servings",
  "raw_ingredients": [
    "500g ức gà phi lê, làm sạch",
    "2 muỗng canh dầu ô liu nguyên chất",
    "1 muỗng cà phê bột tỏi",
    "1/2 muỗng cà phê muối biển"
  ]
}""")

    add_heading_2(doc, "12.2. Dữ liệu đầu vào từ người dùng (User Profile & Target Input)")
    add_code_block(doc, """{
  "user_profile": {
    "user_id": "usr_mc_98231",
    "username": "nguyen_van_a",
    "age": 28,
    "sex": "male",
    "height_cm": 175,
    "weight_kg": 74.5,
    "fitness_goal": "fat_loss"
  },
  "daily_nutrition_target": {
    "target_calories": 2100,
    "target_protein_g": 160,
    "target_carbs_g": 210,
    "target_fat_g": 58
  }
}""")

    add_heading_2(doc, "12.3. Dữ liệu đầu vào từ nhà cung cấp dinh dưỡng (Nutrition Provider Input)")
    add_code_block(doc, """{
  "matched_foods": [
    {
      "query_name": "ức gà",
      "matched_name": "Chicken breast, skinless, raw",
      "serving_size_g": 100,
      "calories_kcal": 120,
      "protein_g": 22.5,
      "carbs_g": 0.0,
      "fat_g": 2.6
    },
    {
      "query_name": "dầu ô liu",
      "matched_name": "Olive oil, extra virgin",
      "serving_size_g": 100,
      "calories_kcal": 884,
      "protein_g": 0.0,
      "carbs_g": 0.0,
      "fat_g": 100.0
    }
  ]
}""")

    add_heading_2(doc, "12.4. Dữ liệu đầu ra tổng hợp của hệ thống (System Output Analysis)")
    add_code_block(doc, """{
  "recipe_summary": {
    "recipe_name": "Ức gà nướng thảo mộc mềm mọng nước",
    "servings": 4,
    "per_serving_nutrition": {
      "calories": 215,
      "protein_g": 28.5,
      "carbs_g": 0.8,
      "fat_g": 7.2
    }
  },
  "personal_evaluation": {
    "target_comparison": {
      "daily_calorie_percentage": 10.2,
      "daily_protein_percentage": 17.8,
      "daily_carbs_percentage": 0.4,
      "daily_fat_percentage": 12.4
    },
    "compatibility_score": 88,
    "compatibility_level": "Rất phù hợp"
  },
  "ai_insights": {
    "explanation": "Món ăn này rất lý tưởng cho mục tiêu giảm mỡ của bạn nhờ hàm lượng protein nạc cao trong khi calo và carbs được kiểm soát ở mức tối thiểu.",
    "recommendations": [
      "Bạn có thể kết hợp thêm 150g khoai lang luộc cùng một phần rau xanh để bổ sung tinh bột tốt và chất xơ cho bữa chính.",
      "Lượng dầu ô liu có thể giảm bớt và xịt nhẹ bằng bình xịt nếu muốn tiết kiệm calo chất béo sâu hơn."
    ]
  }
}""")

    # =========================================================================
    # CHƯƠNG 13
    # =========================================================================
    add_heading_1(doc, "CHƯƠNG 13 — KIẾN TRÚC KHÁI NIỆM")
    add_paragraph(doc, "Hệ thống được thiết kế theo mô hình kiến trúc phân tầng chuẩn doanh nghiệp (Enterprise Layered Architecture), phân định ranh giới trách nhiệm rõ ràng giữa lớp giao diện trình duyệt, lớp ứng dụng điều phối, dịch vụ AI / API mở rộng và nền tảng dữ liệu cốt lõi Macros Calculator:")

    add_heading_2(doc, "13.1. Sơ đồ phân tầng kiến trúc tổng quát")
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

    add_heading_2(doc, "13.2. Phân định vai trò & trách nhiệm các phân tầng")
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

    add_heading_2(doc, "13.3. Sơ đồ xử lý tương tác chi tiết giữa các Engine dịch vụ")
    add_code_block(doc, """                      ┌─────────────────────────────────┐
                      │    Macros Calculator Platform   │
                      │    (Open-Source Core System)    │
                      └────────────────┬────────────────┘
                                       │
                                       │ 1. User Profile & Target APIs
                                       ▼
 ┌────────────────────────────────────────────────────────────────────────┐
 │                     BROWSER EXTENSION (CLIENT-SIDE)                    │
 │                                                                        │
 │  ┌───────────────────────┐             ┌────────────────────────────┐  │
 │  │      Popup / UI       │             │   Content Script Engine    │  │
 │  │  - Hiển thị kết quả   │             │   - Quét cấu trúc DOM      │  │
 │  │  - Xem khuyến nghị AI │             │   - Bóc tách văn bản       │  │
 │  │  - Lưu / Xuất dữ liệu │             │   - Phát hiện Recipe       │  │
 │  └───────────▲───────────┘             └─────────────┬──────────────┘  │
 │              │                                       │                 │
 │              └───────────────────┬───────────────────┘                 │
 │                                  │ 2. Extracted Data                   │
 └──────────────────────────────────┼─────────────────────────────────────┘
                                    │
                                    ▼
 ┌────────────────────────────────────────────────────────────────────────┐
 │                 SYSTEM INTEGRATION & SERVICE LAYER                     │
 │                                                                        │
 │   ┌───────────────────────────┐     ┌──────────────────────────────┐   │
 │   │  Recipe Parsing Engine    │     │  Deterministic Calculator    │   │
 │   │  - Chuẩn hóa nguyên liệu  │────►│  - Tính tổng Calo & Macros   │   │
 │   │  - Quy đổi đơn vị (g/ml)  │     │  - Tính dinh dưỡng khẩu phần │   │
 │   └─────────────┬─────────────┘     └──────────────┬───────────────┘   │
 │                 │                                  │                   │
 │                 │                                  ▼                   │
 │                 │                   ┌──────────────────────────────┐   │
 │                 │                   │  Compatibility Engine        │   │
 │                 │                   │  - Đối soát Profile người dùng│  │
 │                 │                   │  - Thang điểm 0 - 100        │   │
 │                 │                   └──────────────┬───────────────┘   │
 │                 ▼                                  │                   │
 │   ┌───────────────────────────┐                    │                   │
 │   │  Nutrition Data Provider  │                    │                   │
 │   │  - Tra cứu dữ liệu chuẩn  │                    │                   │
 │   └───────────────────────────┘                    │                   │
 │                                                    ▼                   │
 │                                     ┌──────────────────────────────┐   │
 │                                     │  AI Reasoning Service        │   │
 │                                     │  - Giải thích ngữ nghĩa      │   │
 │                                     │  - Đề xuất khuyến nghị món ăn│   │
 │                                     └──────────────────────────────┘   │
 └────────────────────────────────────────────────────────────────────────┘""")

    add_heading_2(doc, "13.4. Luồng dữ liệu và tương tác liên tầng (5 bước)")
    add_bullet(doc, "Extension / Backend đọc User Profile, mục tiêu calo và tỷ lệ phân bổ macros từ Macros Calculator Platform.", bold_prefix="Bước 1 (Đồng bộ Profile & Goals): ")
    add_bullet(doc, "Presentation Layer quét DOM trang web để bóc tách Recipe. Dữ liệu thô chuyển về Application Layer; nếu bài viết phi cấu trúc, AI Service sẽ trích xuất (Ingredient extraction) và chuẩn hóa (Normalization).", bold_prefix="Bước 2 (Trích xuất & Chuẩn hóa): ")
    add_bullet(doc, "Application Layer tra cứu Nutrition API để lấy định lượng chuẩn trên 100g, sau đó tính toán số học xác định 100% tổng Calo/Protein/Carbs/Fat theo khẩu phần (Nutrition Analysis).", bold_prefix="Bước 3 (Định lượng dinh dưỡng): ")
    add_bullet(doc, "Application Layer đối chiếu với mục tiêu cá nhân để chấm điểm (0-100) qua Personal Compatibility, đồng thời AI Service sinh phân tích ngữ nghĩa và gợi ý tối ưu món ăn (Recommendation).", bold_prefix="Bước 4 (Đánh giá tương thích & AI): ")
    add_bullet(doc, "Kết quả phân tích trực quan được trả về hiển thị trên Nutrition panel của Extension; người dùng có thể Export báo cáo hoặc đồng bộ trực tiếp vào Meal data của Macros Calculator.", bold_prefix="Bước 5 (Trình diễn & Ghi nhận Meal Log): ")

    doc.add_paragraph().paragraph_format.space_after = Pt(12)
    add_paragraph(doc, "Tài liệu Đặc tả Yêu cầu Hệ thống (SRS) này thiết lập cơ sở chuẩn mực cho toàn bộ quá trình thiết kế chi tiết, lập trình tích hợp và nghiệm thu đề tài.", bold_prefix="KẾT LUẬN: ", italic=True)

    # Output paths
    out_dir = r"d:\Desktop\Năm 5-kì 1\Công nghệ phát triển ứng dụng doanh nghiệp\AI-Nutrition-Assistant\docs"
    out_path_1 = os.path.join(out_dir, "SRS_Dac_Ta_Yeu_Cau_He_Thong.docx")
    out_path_2 = r"d:\Desktop\Năm 5-kì 1\Công nghệ phát triển ứng dụng doanh nghiệp\SRS_Dac_Ta_Yeu_Cau_He_Thong.docx"

    doc.save(out_path_1)
    doc.save(out_path_2)
    print("SUCCESS: SRS docx files generated successfully.")

if __name__ == "__main__":
    build_srs()
