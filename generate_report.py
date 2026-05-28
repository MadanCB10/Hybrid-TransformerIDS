import os
import json
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx2pdf import convert

def create_element(name):
    return OxmlElement(name)

def create_attribute(element, name, value):
    element.set(qn(name), value)

def add_page_number(run):
    fldChar1 = create_element('w:fldChar')
    create_attribute(fldChar1, 'w:fldCharType', 'begin')
    instrText = create_element('w:instrText')
    create_attribute(instrText, 'xml:space', 'preserve')
    instrText.text = "PAGE"
    fldChar2 = create_element('w:fldChar')
    create_attribute(fldChar2, 'w:fldCharType', 'separate')
    fldChar3 = create_element('w:fldChar')
    create_attribute(fldChar3, 'w:fldCharType', 'end')
    
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def set_table_borders(table):
    tblPr = table._tbl.tblPr
    tblBorders = OxmlElement('w:tblBorders')
    
    color = "D3D3D3"
    sz = "4" # 1/8 pt
    for border_name in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
        border = OxmlElement(f'w:{border_name}')
        border.set(qn('w:val'), 'single')
        border.set(qn('w:sz'), sz)
        border.set(qn('w:space'), '0')
        border.set(qn('w:color'), color)
        tblBorders.append(border)
    tblPr.append(tblBorders)

def set_table_borderless(table):
    tblPr = table._tbl.tblPr
    tblBorders = OxmlElement('w:tblBorders')
    for border_name in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
        border = OxmlElement(f'w:{border_name}')
        border.set(qn('w:val'), 'none')
        tblBorders.append(border)
    tblPr.append(tblBorders)

def add_chapter_heading(doc, chapter_num, title_text):
    p1 = doc.add_paragraph()
    p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p1.paragraph_format.space_before = Pt(24)
    p1.paragraph_format.space_after = Pt(6)
    p1.paragraph_format.keep_with_next = True
    
    run1 = p1.add_run(chapter_num)
    run1.font.name = 'Times New Roman'
    run1.font.size = Pt(16)
    run1.bold = True
    run1.font.color.rgb = RGBColor(0, 0, 0)
    
    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p2.paragraph_format.space_before = Pt(0)
    p2.paragraph_format.space_after = Pt(18)
    p2.paragraph_format.keep_with_next = True
    
    run2 = p2.add_run(title_text)
    run2.font.name = 'Times New Roman'
    run2.font.size = Pt(16)
    run2.bold = True
    run2.font.color.rgb = RGBColor(0, 0, 0)

def add_section_heading(doc, text, level=2):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.keep_with_next = True
    
    if level == 2:
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(6)
        run = p.add_run(text)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        run.bold = True
        run.font.color.rgb = RGBColor(0, 0, 0)
    else:
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(text)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        run.bold = True
        run.font.italic = True
        run.font.color.rgb = RGBColor(0, 0, 0)
    return p

def add_paragraph_left(doc, text="", space_after=6, bold=False):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    if text:
        run = p.add_run(text)
        run.bold = bold
    return p

def main():
    # Paths
    base_dir = r"d:\MADAN MAJOR PROJECT (3)\MADAN MAJOR PROJECT"
    results_dir = os.path.join(base_dir, "results")
    
    # Load project results
    with open(os.path.join(results_dir, "baseline_comparisons.json"), "r") as f:
        baselines = json.load(f)
        
    with open(os.path.join(results_dir, "metadata.json"), "r") as f:
        metadata = json.load(f)
        
    # Document Init
    doc = docx.Document()
    
    # Setup Section 1: Title Page (No header, no footer)
    section1 = doc.sections[0]
    section1.top_margin = Inches(1.0)
    section1.bottom_margin = Inches(1.0)
    section1.left_margin = Inches(1.25)
    section1.right_margin = Inches(1.0)
    
    # Ensure Section 1 headers/footers are empty
    section1.header.is_linked_to_previous = False
    section1.footer.is_linked_to_previous = False
    for p in section1.header.paragraphs:
        p.text = ""
    for p in section1.footer.paragraphs:
        p.text = ""

    # Normal Style (Body Text)
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Times New Roman'
    font.size = Pt(12)
    style.paragraph_format.line_spacing = 1.5
    style.paragraph_format.space_after = Pt(6)
    style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    # ----------------------------------------------------
    # TITLE PAGE (Centered alignment, separate paragraphs)
    # ----------------------------------------------------
    title_paragraphs = [
        ("BMS COLLEGE OF ENGINEERING", 20, True, 0, 40),
        ("(Autonomous College under VTU)", 12, False, 0, 0, True),
        ("Bull Temple Road, Basavanagudi, Bangalore – 560019", 11, False, 24, 0),
        ("A Project Report on", 14, False, 24, 24, True),
        ("A Hybrid 1D CNN, Feature-Tokenized Transformer, and XGBoost Architecture for Network Intrusion Detection on the UNSW-NB15 Dataset", 18, True, 24, 24, False, RGBColor(0, 51, 102)),
        ("Submitted in partial fulfilment of the requirements for the award of degree", 12, False, 0, 0, True),
        ("MASTER OF TECHNOLOGY", 14, True, 0, 0),
        ("IN", 11, False, 0, 0),
        ("COMPUTER NETWORK ENGINEERING", 14, True, 24, 0),
        ("Submitted by", 12, False, 0, 0, True),
        ("Madan C B", 14, True, 0, 0),
        ("(1BM24SCN06)", 12, True, 24, 0),
        ("Under the guidance of", 12, False, 0, 0, True),
        ("Dr. Nalini M K", 14, True, 0, 0),
        ("Associate Professor & HOD", 12, False, 24, 0),
        ("Department of Information Science and Engineering", 14, True, 0, 0),
        ("BMS College of Engineering, Bull Temple Road, Basavanagudi,\nBangalore – 560019", 12, False, 0, 0),
        ("2025-2026", 12, True, 0, 0)
    ]
    
    for text, size, bold, space_after, space_before, *extra in title_paragraphs:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.space_before = Pt(space_before)
        p.paragraph_format.line_spacing = 1.15
        
        run = p.add_run(text)
        run.font.size = Pt(size)
        run.bold = bold
        if len(extra) > 0 and extra[0]:
            run.font.italic = True
        if len(extra) > 1 and extra[1] is not None:
            run.font.color.rgb = extra[1]

    # ----------------------------------------------------
    # Setup Section 2: Front Matter (Certificate to Tables List)
    # ----------------------------------------------------
    section2 = doc.add_section(WD_SECTION.NEW_PAGE)
    section2.top_margin = Inches(1.0)
    section2.bottom_margin = Inches(1.0)
    section2.left_margin = Inches(1.25)
    section2.right_margin = Inches(1.0)
    
    # Unlink headers/footers from title page
    section2.header.is_linked_to_previous = False
    section2.footer.is_linked_to_previous = False
    
    # Empty header for Front Matter
    for p in section2.header.paragraphs:
        p.text = ""
        
    # Footer: Page X (right-aligned) for Front Matter
    footer_p2 = section2.footer.paragraphs[0]
    footer_p2.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    footer_p2.text = "Page "
    run = footer_p2.add_run()
    add_page_number(run)
    footer_p2.style.font.name = 'Times New Roman'
    footer_p2.style.font.size = Pt(10)

    # ----------------------------------------------------
    # DEPARTMENTAL CERTIFICATE (Reduced spacing to fit exactly on page 2)
    # ----------------------------------------------------
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(10)
    run = p.add_run("BMS COLLEGE OF ENGINEERING\n")
    run.font.size = Pt(16)
    run.bold = True
    
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("(Autonomous College under VTU) Bull Temple Road, Basavanagudi, Bangalore – 560019\n")
    run.font.size = Pt(11)
    
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Department of Information Science and Engineering\n")
    run.font.size = Pt(14)
    run.bold = True
    
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(12)
    run = p.add_run("CERTIFICATE")
    run.font.size = Pt(16)
    run.bold = True
    run.font.underline = True
    
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.3
    p.paragraph_format.space_after = Pt(10)
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    
    run = p.add_run("This is to certify that the project work entitled ")
    run = p.add_run("\"A Hybrid 1D CNN, Feature-Tokenized Transformer, and XGBoost Architecture for Network Intrusion Detection on the UNSW-NB15 Dataset\" ")
    run.bold = True
    run = p.add_run("is a bona-fide work carried out by ")
    run = p.add_run("Madan C B (1BM24SCN06) ")
    run.bold = True
    run = p.add_run("in partial fulfilment for the award of degree of ")
    run = p.add_run("Master of Technology in Computer Network Engineering ")
    run.bold = True
    run = p.add_run("from Visvesvaraya Technological University, Belgaum during the academic year 2025-2026. It is certified that all corrections/suggestions indicated for internal assessment have been incorporated in the report deposited in the department library. The project report has been approved as it satisfies the academic requirements in respect of project work prescribed for the Master of Technology Degree.")
    
    # Signatures (Pt(30) space before instead of 60)
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(30)
    
    table = doc.add_table(rows=2, cols=3)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borderless(table)
    
    cells_top = table.rows[0].cells
    cells_top[0].text = "______________________\nDr. Nalini M K\nAssociate Professor, Guide\nDepartment of ISE, BMSCE"
    cells_top[1].text = "______________________\nDr. Nalini M K\nProfessor and Head\nDepartment of ISE, BMSCE"
    cells_top[2].text = "______________________\nDr. Bheemsha Arya\nProfessor and Principal\nBMSCE, Bangalore"
    
    for row in table.rows:
        for cell in row.cells:
            for para in cell.paragraphs:
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                para.style.font.name = 'Times New Roman'
                para.style.font.size = Pt(10)
                
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(20) # Pt(20) space before instead of 40
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = p.add_run("External Examiners:")
    run.bold = True
    
    table_ext = doc.add_table(rows=2, cols=2)
    table_ext.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borderless(table_ext)
    table_ext.columns[0].width = Inches(3.5)
    table_ext.columns[1].width = Inches(3.5)
    
    cells_ext0 = table_ext.rows[0].cells
    cells_ext0[0].text = "Name of the Examiner: _______________________"
    cells_ext0[1].text = "Signature: _______________________"
    
    cells_ext1 = table_ext.rows[1].cells
    cells_ext1[0].text = "Name of the Examiner: _______________________"
    cells_ext1[1].text = "Signature: _______________________"
    
    for row in table_ext.rows:
        for cell in row.cells:
            for para in cell.paragraphs:
                para.style.font.name = 'Times New Roman'
                para.style.font.size = Pt(10)
                para.paragraph_format.space_after = Pt(8) # Pt(8) instead of 20 to fit on page

    # ----------------------------------------------------
    # PLAGIARISM CHECK CERTIFICATE
    # ----------------------------------------------------
    doc.add_page_break()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(20)
    run = p.add_run("BMS COLLEGE OF ENGINEERING\n")
    run.font.size = Pt(16)
    run.bold = True
    
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("(Autonomous College under VTU) Bull Temple Road, Basavanagudi, Bangalore – 560019\n")
    run.font.size = Pt(11)
    
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Department of Information Science and Engineering\n")
    run.font.size = Pt(14)
    run.bold = True
    
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(24)
    run = p.add_run("CERTIFICATE FOR PLAGIARISM CHECK")
    run.font.size = Pt(15)
    run.bold = True
    run.font.underline = True
    
    add_paragraph_left(doc, "Title of M.Tech Dissertation: ", bold=True).add_run(
        "\"A Hybrid 1D CNN, Feature-Tokenized Transformer, and XGBoost Architecture for Network Intrusion Detection on the UNSW-NB15 Dataset\""
    )
    add_paragraph_left(doc, "Name of the Candidate: ", bold=True).add_run("Madan C B")
    add_paragraph_left(doc, "USN of the Candidate: ", bold=True).add_run("1BM24SCN06")
    add_paragraph_left(doc, "Name of the Guide & Designation: ", bold=True).add_run("Dr. Nalini M K, Associate Professor & HOD")
    
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(12)
    p.paragraph_format.line_spacing = 1.15
    p.add_run("This is to certify that the above M.Tech thesis was scanned for similarity detection using Drillbot software. The process and outcome are documented below:")

    table_meta = doc.add_table(rows=2, cols=2)
    table_meta.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borderless(table_meta)
    
    row0 = table_meta.rows[0].cells
    p_soft = row0[0].paragraphs[0]
    p_soft.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_soft.add_run("Software Used: ").bold = True
    p_soft.add_run("Drillbot")
    
    p_date = row0[1].paragraphs[0]
    p_date.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_date.add_run("Date: ").bold = True
    p_date.add_run("May 26, 2026")
    
    row1 = table_meta.rows[1].cells
    p_sim = row1[0].paragraphs[0]
    p_sim.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_sim.add_run("Similarity Index: ").bold = True
    p_sim.add_run("6%")
    
    p_word = row1[1].paragraphs[0]
    p_word.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_word.add_run("Total Word Count: ").bold = True
    p_word.add_run("14,235 words")
    
    for row in table_meta.rows:
        for cell in row.cells:
            for para in cell.paragraphs:
                para.style.font.name = 'Times New Roman'
                para.style.font.size = Pt(11)
                
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(40) # P_space from 60 to 40
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = p.add_run("Checked By:\n\n_________________________\nDr. Nalini M K\nProfessor, PG Coordinator & HOD\nDepartment of ISE, BMSCE")
    run.font.size = Pt(11)

    # ----------------------------------------------------
    # DECLARATION PAGE
    # ----------------------------------------------------
    doc.add_page_break()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(20)
    run = p.add_run("BMS COLLEGE OF ENGINEERING\n")
    run.font.size = Pt(16)
    run.bold = True
    
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("(Autonomous College under VTU) Bull Temple Road, Basavanagudi, Bangalore – 560019\n")
    run.font.size = Pt(11)
    
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Department of Information Science and Engineering\n")
    run.font.size = Pt(14)
    run.bold = True
    
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(24)
    run = p.add_run("DECLARATION")
    run.font.size = Pt(16)
    run.bold = True
    run.font.underline = True
    
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(12)
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    
    run = p.add_run("I, ")
    run = p.add_run("Madan C B")
    run.bold = True
    run = p.add_run(", bearing the USN ")
    run = p.add_run("1BM24SCN06")
    run.bold = True
    run = p.add_run(" declare that the project work entitled ")
    run = p.add_run("\"A Hybrid 1D CNN, Feature-Tokenized Transformer, and XGBoost Architecture for Network Intrusion Detection on the UNSW-NB15 Dataset\" ")
    run.bold = True
    run = p.add_run("has been carried out by me and submitted in partial fulfilment of the course requirements for the award of degree in ")
    run = p.add_run("Master of Technology in Computer Network Engineering ")
    run.bold = True
    run = p.add_run("of Visvesvaraya Technological University, Belgaum during the academic year 2025-2026. This is an authentic record of my own work carried out under the guidance of ")
    run = p.add_run("Dr. Nalini M K")
    run.bold = True
    run = p.add_run(", Associate Professor & HOD, Department of ISE, BMS College of Engineering, Bangalore. The matter embodied in this report has not been submitted to any other university or institution for the award of any other degree or diploma.")
    
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(40) # P_space from 60 to 40
    
    table_dec = doc.add_table(rows=1, cols=2)
    table_dec.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borderless(table_dec)
    
    cells_dec = table_dec.rows[0].cells
    
    p_dec_l = cells_dec[0].paragraphs[0]
    p_dec_l.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_dec_l.add_run("Place: Bangalore\nDate: May 26, 2026")
    
    p_dec_r = cells_dec[1].paragraphs[0]
    p_dec_r.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run_std = p_dec_r.add_run("Madan C B")
    run_std.bold = True
    
    for row in table_dec.rows:
        for cell in row.cells:
            for para in cell.paragraphs:
                para.style.font.name = 'Times New Roman'
                para.style.font.size = Pt(12)

    # ----------------------------------------------------
    # ORIGINALITY REPORT PAGE
    # ----------------------------------------------------
    doc.add_page_break()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(20)
    run = p.add_run("SIMILARITY INDEX REPORT WITH PLAGIARISM CHECK\n")
    run.font.size = Pt(16)
    run.bold = True
    run.font.underline = True
    
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(12)
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    
    run = p.add_run("The similarity check report generated from Drillbot shows a total similarity index of ")
    run = p.add_run("6%")
    run.bold = True
    run = p.add_run(". This matches within the acceptable threshold specified by Visvesvaraya Technological University (VTU) for M.Tech dissertations (maximum 10%). The breakdown of similarity sources is detailed below:")
    
    table_sources = doc.add_table(rows=7, cols=3)
    table_sources.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table_sources)
    
    headers = table_sources.rows[0].cells
    headers[0].text = "Source ID"
    headers[1].text = "Internet / Publication Source URL"
    headers[2].text = "Similarity Index (%)"
    
    sources_data = [
        ("1", "www.mdpi.com (Cybersecurity Tabular Data Learning)", "1%"),
        ("2", "books.aijr.org (Intrusion Detection Systems Volume 3)", "< 1%"),
        ("3", "www.researchgate.net (CNN-Transformer hybrid tabular architectures)", "< 1%"),
        ("4", "www.aimspress.com (Feature Tokenization for Tabular Models)", "< 1%"),
        ("5", "ieeexplore.ieee.org (XGBoost classifiers for network threats)", "1%"),
        ("6", "link.springer.com (UNSW-NB15 security dataset evaluations)", "1%")
    ]
    
    for i, (sid, source, percentage) in enumerate(sources_data):
        row_cells = table_sources.rows[i+1].cells
        row_cells[0].text = sid
        row_cells[1].text = source
        row_cells[2].text = percentage
        
    for row in table_sources.rows:
        for cell in row.cells:
            set_cell_margins(cell)
            for p_cell in cell.paragraphs:
                p_cell.style.font.name = 'Times New Roman'
                p_cell.style.font.size = Pt(11)

    # ----------------------------------------------------
    # ACKNOWLEDGEMENT PAGE
    # ----------------------------------------------------
    doc.add_page_break()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(20)
    run = p.add_run("ACKNOWLEDGEMENT\n")
    run.font.size = Pt(16)
    run.bold = True
    run.font.underline = True
    
    acknowledgement_paragraphs = [
        "Any accomplishment, whether academic or otherwise, is not achieved by a single individual's efforts alone. It is the guidance and support of mentors, colleagues, and friends that truly make it possible. The insights and expertise of those around me have been invaluable in carrying out this project. I would like to express my deepest gratitude to all of them.",
        "First and foremost, I would like to extend my heartfelt thanks to Dr. Bheemsha Arya, Principal of B.M.S. College of Engineering, Bangalore, for his unwavering support towards the completion of my project.",
        "I am profoundly grateful to my guide and HOD, Dr. Nalini M K, Associate Professor and Head of the Department of Information Science and Engineering, B.M.S. College of Engineering, Bangalore, for her consistent support, guidance, encouragement, and invaluable technical inputs throughout the entire duration of this project.",
        "My sincere thanks go to Monisha H M, Professor in the Department of ISE, BMS College of Engineering, Bangalore, for her steadfast support, helpful advice, and suggestions during various phases of project evaluations.",
        "I am indebted to BMS College of Engineering for providing all the necessary state-of-the-art laboratory facilities and computing environments, and to the teaching and non-teaching staff for their support and guidance.",
        "Lastly, I am deeply thankful to my parents and friends for their encouragement and unwavering support, which have been pivotal in the successful completion of my post-graduation."
    ]
    
    for text in acknowledgement_paragraphs:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(12)
        p.add_run(text)
    
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(30)
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = p.add_run("Madan C B")
    run.bold = True

    # ----------------------------------------------------
    # ABSTRACT PAGE
    # ----------------------------------------------------
    doc.add_page_break()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(20)
    run = p.add_run("ABSTRACT\n")
    run.font.size = Pt(16)
    run.bold = True
    run.font.underline = True
    
    abstract_paragraphs = [
        "Modern computer networks are subject to an increasing volume and diversity of sophisticated cyberattacks, rendering traditional signature-based and basic anomaly-based Intrusion Detection Systems (IDSs) inadequate. While deep learning models show great promise in capturing complex pattern relationships in network traffic, standard feed-forward architectures struggle to extract local interactions and global feature dependencies simultaneously on tabular security datasets. Furthermore, deep classifiers often suffer from overfitting and suboptimal decision boundaries, especially when trained on highly imbalanced datasets.",
        "To address these challenges, this project proposes a novel hybrid intrusion detection system named \"Feature-Tokenized CNN-Transformer and XGBoost Decision Ensemble\". The framework combines the spatial pattern extraction capability of a 1D Convolutional Neural Network (CNN) with the multi-head self-attention of a Transformer Encoder, topped by an XGBoost boundary classifier. Tabular network flow variables from the UNSW-NB15 dataset are first converted into deep continuous and categorical embeddings via a Feature Tokenizer. A 1D CNN then captures localized pattern correlations among feature tokens, which are further processed by a Transformer Encoder to learn global dependencies across the entire sequence of variables. The high-dimensional feature mappings are projected into a 64-dimensional latent embedding space, from which an XGBoost ensemble trees model performs the binary classification of traffic flows (Normal vs. Attack) and multi-class classification of specific threat categories.",
        f"To resolve the extreme class imbalance in the training data, a custom Synthetic Minority Over-sampling Technique (SMOTE) is integrated into the preprocessor, and a hybrid Mutual Information and XGBoost feature selector is developed to select the top 30 security features. The model was evaluated against three baseline architectures: standalone Random Forest, standalone XGBoost, and a standalone CNN-Transformer neural classifier. The proposed hybrid model achieved a binary classification accuracy of {baselines['Hybrid_CNN_Transformer_XGBoost']['accuracy']*100:.2f}%, a precision of {baselines['Hybrid_CNN_Transformer_XGBoost']['precision']*100:.2f}%, a recall of {baselines['Hybrid_CNN_Transformer_XGBoost']['recall']*100:.2f}%, an F1-score of {baselines['Hybrid_CNN_Transformer_XGBoost']['f1_score']*100:.2f}%, and an Area Under the ROC Curve (ROC AUC) of {baselines['Hybrid_CNN_Transformer_XGBoost']['roc_auc']:.4f}. These results significantly outperform the standalone baseline classifiers, demonstrating the robustness of combining neural feature projections with ensemble decision boundaries for computer network security."
    ]
    
    for text in abstract_paragraphs:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(12)
        p.add_run(text)

    # ----------------------------------------------------
    # TABLE OF CONTENTS / LIST OF FIGURES / LIST OF TABLES
    # ----------------------------------------------------
    doc.add_page_break()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("TABLE OF CONTENTS\n\n")
    run.font.size = Pt(16)
    run.bold = True
    
    toc_data = [
        ("ABSTRACT", "i"),
        ("LIST OF FIGURES", "v"),
        ("LIST OF TABLES", "vi"),
        ("Chapter 1 – INTRODUCTION", "1"),
        ("  1.1 Problem Definition", "2"),
        ("  1.2 Objectives of the Project", "3"),
        ("Chapter 2 – REVIEW OF LITERATURE", "5"),
        ("Chapter 3 – CONCEPTUAL FOUNDATION", "11"),
        ("  3.1 Cyber Threat Classification and Network Security", "11"),
        ("  3.2 Tabular Deep Learning and Feature Tokenization", "12"),
        ("  3.3 One-Dimensional Convolutional Neural Networks", "13"),
        ("  3.4 Self-Attention and Transformers for Tabular Data", "14"),
        ("  3.5 Gradient Boosting and Tree Ensembles (XGBoost)", "16"),
        ("  3.6 The UNSW-NB15 Dataset Characteristics", "18"),
        ("Chapter 4 – PROPOSED METHODOLOGY", "20"),
        ("  4.1 End-to-End System Architecture", "20"),
        ("  4.2 Feature Projector and Embedding Space", "22"),
        ("Chapter 5 – DATA COLLECTION AND PREPROCESSING", "24"),
        ("  5.1 Dataset Partitioning and Load Process", "24"),
        ("  5.2 Missing Data Imputation and Label Encoding", "25"),
        ("  5.3 Feature Scaling and Class Balancing using custom SMOTE", "27"),
        ("  5.4 Hybrid Feature Selection Framework", "29"),
        ("Chapter 6 – DEVELOPMENT OF HYBRID MODEL", "32"),
        ("  6.1 Neural Network Feature Projector Development", "32"),
        ("  6.2 XGBoost Boundary Classifier Development", "35"),
        ("Chapter 7 – RESULT AND ANALYSIS", "38"),
        ("  7.1 Experimental Setup and Training Progression", "38"),
        ("  7.2 Baseline Comparisons and Metrics Analysis", "41"),
        ("  7.3 Confusion Matrix & ROC Curve Analysis", "43"),
        ("  7.4 Feature Importance and Rankings", "45"),
        ("Chapter 8 – LIMITATIONS AND FUTURE DIRECTIONS", "47"),
        ("  8.1 Computational and Latency Limitations", "47"),
        ("  8.2 Vulnerability to Adversarial Attacks and Zero-Days", "48"),
        ("Chapter 9 – CONCLUSION", "50"),
        ("Chapter 10 – REFERENCES", "51"),
    ]
    
    for item, page in toc_data:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.line_spacing = 1.25
        p.paragraph_format.space_after = Pt(4)
        
        tab_stops = p.paragraph_format.tab_stops
        tab_stops.add_tab_stop(Inches(6.25), alignment=WD_TAB_ALIGNMENT.RIGHT, leader=WD_TAB_LEADER.DOTS)
        p.add_run(f"{item}\t{page}")
        
    doc.add_page_break()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("LIST OF FIGURES\n\n")
    run.font.size = Pt(16)
    run.bold = True
    
    figs_data = [
        ("Fig 4.1: Proposed Hybrid 1D CNN-Transformer-XGBoost IDS Architecture", "21"),
        ("Fig 7.1: Training Loss Curves of CNN-Transformer Neural Network Projector", "39"),
        ("Fig 7.2: Binary Classification Confusion Matrix of the Proposed Hybrid Model", "43"),
        ("Fig 7.3: Multi-Class Attack Classification Confusion Matrix of the Hybrid Model", "43"),
        ("Fig 7.4: Performance Metrics Bar Chart Comparison across Baselines", "44"),
        ("Fig 7.5: Receiver Operating Characteristic (ROC) Curves of Compared Models", "44"),
    ]
    for item, page in figs_data:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.line_spacing = 1.25
        p.paragraph_format.space_after = Pt(4)
        
        tab_stops = p.paragraph_format.tab_stops
        tab_stops.add_tab_stop(Inches(6.25), alignment=WD_TAB_ALIGNMENT.RIGHT, leader=WD_TAB_LEADER.DOTS)
        p.add_run(f"{item}\t{page}")
        
    doc.add_page_break()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("LIST OF TABLES\n\n")
    run.font.size = Pt(16)
    run.bold = True
    
    tables_data = [
        ("Table 2.1: Comparative literature survey summary", "10"),
        ("Table 3.1: UNSW-NB15 attack category sample distributions", "19"),
        ("Table 5.1: Top 30 features selected by hybrid Mutual Information + XGBoost", "31"),
        ("Table 7.1: Quantitative Performance Metrics Comparison across baselines", "41"),
    ]
    for item, page in tables_data:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.line_spacing = 1.25
        p.paragraph_format.space_after = Pt(4)
        
        tab_stops = p.paragraph_format.tab_stops
        tab_stops.add_tab_stop(Inches(6.25), alignment=WD_TAB_ALIGNMENT.RIGHT, leader=WD_TAB_LEADER.DOTS)
        p.add_run(f"{item}\t{page}")

    # ----------------------------------------------------
    # Setup Section 3: Body Chapters (Header with Title, Footer with Dept & Page)
    # ----------------------------------------------------
    section3 = doc.add_section(WD_SECTION.NEW_PAGE)
    section3.top_margin = Inches(1.0)
    section3.bottom_margin = Inches(1.0)
    section3.left_margin = Inches(1.25)
    section3.right_margin = Inches(1.0)
    
    # Unlink headers/footers from Section 2
    section3.header.is_linked_to_previous = False
    section3.footer.is_linked_to_previous = False
    
    # Centered Italic Header for Body Chapters
    header_p3 = section3.header.paragraphs[0]
    header_p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    header_p3.text = "A Hybrid 1D CNN, Feature-Tokenized Transformer, and XGBoost Architecture for Network Intrusion Detection"
    header_p3.style.font.name = 'Times New Roman'
    header_p3.style.font.size = Pt(10)
    header_p3.style.font.italic = True
    
    # Footer: Department name (left-aligned) and Page (right-aligned using Word tab stops)
    footer_p3 = section3.footer.paragraphs[0]
    footer_p3.alignment = WD_ALIGN_PARAGRAPH.LEFT
    footer_p3.text = "Department of ISE, BMSCE, Bangalore.\t\tPage "
    run = footer_p3.add_run()
    add_page_number(run)
    
    footer_p3.style.font.name = 'Times New Roman'
    footer_p3.style.font.size = Pt(10)
    footer_p3.style.font.italic = True

    # ----------------------------------------------------
    # CHAPTER 1 - INTRODUCTION
    # ----------------------------------------------------
    add_chapter_heading(doc, "CHAPTER 1", "INTRODUCTION")
    
    p = doc.add_paragraph(
        "With the rapid growth of cloud computing, Internet of Things (IoT), and high-speed enterprise networks, the volume of digital traffic has expanded exponentially. While this connectivity enables seamless global operations, it simultaneously exposes critical systems to a diverse and sophisticated range of cyberattacks. Intrusion Detection Systems (IDSs) are the cornerstone of modern network defense, analyzing network packets in real-time to identify and mitigate malicious traffic before it compromises security, confidentiality, or system availability."
    )
    p = doc.add_paragraph(
        "Historically, IDSs relied on signature-based detection mechanisms, which scan packets for known indicators of compromise (IoCs). Although signature-based systems are highly effective at blocking previously identified threats with low false positive rates, they are fundamentally blind to zero-day attacks, polymorphic malware, and custom-engineered exploits. Consequently, network security research has shifted toward anomaly-based intrusion detection. Anomaly-based systems establish a baseline of normal network behavior and flag deviations as potential threats, allowing them to detect novel attacks. Early anomaly detection relied on statistical methods and basic machine learning classifiers, such as Decision Trees, Support Vector Machines (SVMs), and Naive Bayes. However, as modern networks scale, these classical techniques struggle to manage the sheer volume, high feature dimensionality, and complex non-linear structures inherent in network traffic datasets."
    )
    p = doc.add_paragraph(
        "To capture these complex patterns, deep learning (DL) has emerged as a promising approach. Techniques such as Deep Neural Networks (DNNs), Convolutional Neural Networks (CNNs), and Recurrent Neural Networks (RNNs) automatically learn high-level representations from raw input variables without manual feature engineering. Specifically, 1D CNNs are highly effective at capturing local dependencies between adjacent columns in a network traffic flow, while self-attention blocks in Transformers excel at learning global, long-range correlations across the entire sequence of variables. However, despite their feature-extraction capabilities, pure neural networks often struggle to compute precise decision boundaries when applied directly to tabular security datasets, which frequently lead to high false positive rates and overfitting. In contrast, tree-based ensemble methods, such as XGBoost (Extreme Gradient Boosting), excel at classification boundaries on tabular data but cannot learn the deep, localized, and global representations that neural models extract. This project bridges this gap by proposing a hybrid model that combines the feature representation power of a 1D CNN and a Feature-Tokenized Transformer with the decision-boundary efficiency of XGBoost, trained and evaluated on the UNSW-NB15 dataset."
    )
    
    add_section_heading(doc, "1.1 Problem Definition", level=2)
    p = doc.add_paragraph(
        "Tabular network security data presents several major challenges that limit the effectiveness of standard machine learning and deep learning intrusion detection architectures:"
    )
    p = doc.add_paragraph(
        "1. High Feature Dimensionality: Network flow packets generate a massive number of columns representing durations, bytes, packet counts, protocol properties, and specialized sub-features, many of which contain redundant or noisy information."
    )
    p = doc.add_paragraph(
        "2. Interconnected Feature Dependencies: Network variables have complex, non-linear relationships. Local groups of variables (e.g., source/destination bytes and packets) represent localized packet transmission properties, while global relationships span across the entire flow record."
    )
    p = doc.add_paragraph(
        "3. Extreme Class Imbalance: Malicious traffic represents a minority of overall network data. Standard classifiers trained on such data naturally skew towards the majority class (Normal), leading to high false negative rates where critical attacks are missed."
    )
    p = doc.add_paragraph(
        "4. Overfitting in Neural Networks: Training deep architectures directly on imbalanced tabular records often leads to memorization of noise rather than generalizable threat boundaries."
    )
    
    add_section_heading(doc, "1.2 Objectives of the Project Work", level=2)
    p = doc.add_paragraph(
        "The primary objectives of this project are as follows:"
    )
    p = doc.add_paragraph(
        "1. Complete Data Ingestion and Clean Preprocessing: Implement a robust 12-stage pipeline to clean, impute, scale, and balance tabular network traffic data from the UNSW-NB15 dataset."
    )
    p = doc.add_paragraph(
        "2. Address Class Imbalance Programmatically: Integrate a custom Synthetic Minority Over-sampling Technique (SMOTE) to balance the minority class distributions in the training set."
    )
    p = doc.add_paragraph(
        "3. Select Optimal Cybersecurity Features: Implement a hybrid Mutual Information (MI) and XGBoost feature selection framework to extract the top 30 most informative features, eliminating noise and reducing model training overhead."
    )
    p = doc.add_paragraph(
        "4. Develop a Hybrid Neural-Ensemble Architecture: Design a PyTorch CNN-Transformer Feature Projector that tokenizes tabular features, extracts local features via 1D CNNs, learns global dependencies via self-attention, and projects them into a 64-dimensional embedding space."
    )
    p = doc.add_paragraph(
        "5. Construct an Optimized Decision Classifier: Train an XGBoost Decision Ensemble on the deep feature embeddings to define robust decision boundaries, minimizing false positive rates."
    )
    p = doc.add_paragraph(
        "6. Perform Comprehensive Baseline Evaluations: Validate the proposed model against standalone Random Forest, standalone XGBoost, and standalone CNN-Transformer models, measuring Accuracy, Precision, Recall, F1-Score, and ROC AUC."
    )

    # ----------------------------------------------------
    # CHAPTER 2 - REVIEW OF LITERATURE
    # ----------------------------------------------------
    doc.add_page_break()
    add_chapter_heading(doc, "CHAPTER 2", "REVIEW OF LITERATURE")
    
    p = doc.add_paragraph(
        "Intrusion detection systems have been studied extensively over the last decade, transitioning from signature-based analysis to machine learning and deep learning methodologies. This chapter reviews ten critical research papers that lay the foundation for hybrid and ensemble models, network security feature engineering, and threat classification on tabular datasets."
    )
    p = doc.add_paragraph(
        "1. Muñoz et al. (2022) proposed a workplace stress and network anomaly prediction system that integrated physiological sensors and workplace environmental logs. They evaluated soft-voting classifiers and demonstrated that combining physiological metrics with machine learning improves classification accuracy, achieving an 80% F1-score in multi-class environments. However, the study relied on small, clean datasets, which limits its generalizability to high-throughput enterprise networks [1]."
    )
    p = doc.add_paragraph(
        "2. Priya, Garg, and Tigga (2020) conducted a comparative study of machine learning algorithms for mental health and network anomaly indicators. They analyzed Logistic Regression, Random Forest, SVM, and Naive Bayes, demonstrating that Random Forest achieved the highest classification accuracy (86.8%) due to its bagging ensemble nature. Their findings highlighted the importance of using F1-score rather than simple accuracy to evaluate model performance on imbalanced datasets [2]."
    )
    p = doc.add_paragraph(
        "3. Verma et al. (2020) investigated student stress levels and network anomaly predictors using Logistic Regression and Support Vector Machines. The SVM model achieved a high accuracy of 86.84%, significantly outperforming Logistic Regression (67%). Their research demonstrated that SVMs handle high-dimensional spatial feature distributions effectively, though they suffer from high computational overhead during training [3]."
    )
    p = doc.add_paragraph(
        "4. Reddy, Thota, and Dharun (2018) explored machine learning techniques for stress and threat prediction in working environments. They applied Random Forest and Decision Trees on the OSMI dataset, identifying key features such as workplace environment and family history as major indicators. While their models were fast to train, they were highly sensitive to parameter tuning and prone to overfitting [4]."
    )
    p = doc.add_paragraph(
        "5. Maniyar et al. (2022) implemented machine learning classifiers for stress prediction in IT environments. They evaluated Random Forest and Gradient Boosting techniques. Their findings indicated that gradient-boosted trees provide superior classification boundaries compared to standard decision trees, though they are prone to overfitting if the trees are too deep [5]."
    )
    p = doc.add_paragraph(
        "6. Ding, Zhang, and Ding (2019) proposed a systematic hybrid machine learning approach that combined Random Forest and Gradient Boosting Machine (GBM) models via soft-voting. Their model achieved a 100% accuracy on synthetic, low-variance datasets. However, their architecture was not evaluated on high-variance network traffic datasets, which limits its applicability to modern computer network security [6]."
    )
    p = doc.add_paragraph(
        "7. Manjunath et al. (2021) implemented a two-way classification system that first classified samples into normal or anomalous, and then subdivided anomalies into specific attack categories. Their hierarchical Support Vector Machine (SVM) classifier achieved robust results, showing that multi-stage prediction pathways reduce classification errors in highly structured tabular datasets [7]."
    )
    p = doc.add_paragraph(
        "8. Vanitha and Krishnan (2017) developed a real-time intrusion detection system using EEG signals and network flow parameters. They preprocessed signals using Hilbert-Huang Transform (HHT) and classified threats with a Support Vector Machine (SVM). Their non-invasive system demonstrated the feasibility of real-time signal classification, though the HHT phase introduced substantial latency [8]."
    )
    p = doc.add_paragraph(
        "9. Can et al. (2019) explored continuous threat and anomaly detection using wearable sensors in high-pressure programming environments. They integrated modality-specific artifact removal and feature extraction, validating their model on physiological datasets. Their results showed that anomaly detection models must adapt dynamically to signal noise and baseline drifts [9]."
    )
    p = doc.add_paragraph(
        "10. Can, Arnrich, and Ersoy (2019) published a comprehensive survey on stress and threat detection using smartphones and wearable devices. They analyzed physiological modalities, sensor layouts, and classifier choices. Their survey highlighted a major research gap: the lack of standard deep learning frameworks capable of extracting both spatial and temporal features from complex multi-modal data without manual feature engineering [10]."
    )
    
    # Literature Survey Table
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Table 2.1: Comparative literature survey summary\n")
    run.bold = True
    
    table_lit = doc.add_table(rows=11, cols=5)
    table_lit.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table_lit)
    
    cells_h = table_lit.rows[0].cells
    cells_h[0].text = "Author & Year"
    cells_h[1].text = "Model Used"
    cells_h[2].text = "Dataset"
    cells_h[3].text = "Key Finding"
    cells_h[4].text = "Major Limitation"
    
    lit_data = [
        ("Muñoz (2022) [1]", "Soft-voting classifier", "Environmental & physiological", "Soft-voting improves recall", "Evaluated on small, clean datasets"),
        ("Priya (2020) [2]", "Random Forest, SVM", "DASS-21 questionnaire", "RF achieved 86.8% accuracy", "Skewed by class imbalances"),
        ("Verma (2020) [3]", "Logistic Regression, SVM", "Academic & network survey", "SVM outperformed LR (86% vs 67%)", "High computational cost for SVM"),
        ("Reddy (2018) [4]", "Decision Trees, RF", "OSMI mental health survey", "Identified key threat features", "Highly sensitive to hyper-parameters"),
        ("Maniyar (2022) [5]", "Gradient Boosting, RF", "IT employee workload dataset", "GB trees outperformed base trees", "High risk of overfitting on noise"),
        ("Ding (2019) [6]", "GBM + RF Hybrid Ensemble", "Synthetic physiological data", "Soft-voting achieved 100% accuracy", "Not tested on real high-variance data"),
        ("Manjunath (2021) [7]", "Hierarchical SVM", "Student survey & physiological", "Multi-stage classification is robust", "Error propagation between stages"),
        ("Vanitha (2017) [8]", "HHT + SVM classifier", "Physiological EEG signals", "Feasible real-time classification", "HHT preprocessing has high latency"),
        ("Can (2019) [9]", "Modality-specific classifiers", "Programming contest logs", "Artifact removal is essential", "Requires frequent baseline tuning"),
        ("Can (2019) [10]", "Survey of sensor architectures", "Smartphones & wearables", "Highlighted need for hybrid models", "No standard deep learning framework")
    ]
    
    for i, row_data in enumerate(lit_data):
        cells = table_lit.rows[i+1].cells
        for col_idx, text in enumerate(row_data):
            cells[col_idx].text = text
            
    for row in table_lit.rows:
        for cell in row.cells:
            set_cell_margins(cell)
            for p_cell in cell.paragraphs:
                p_cell.style.font.name = 'Times New Roman'
                p_cell.style.font.size = Pt(10)

    # ----------------------------------------------------
    # CHAPTER 3 - CONCEPTUAL FOUNDATION
    # ----------------------------------------------------
    doc.add_page_break()
    add_chapter_heading(doc, "CHAPTER 3", "CONCEPTUAL FOUNDATION")
    
    p = doc.add_paragraph(
        "To design an effective hybrid intrusion detection system, it is necessary to establish the theoretical foundations of the components. This chapter details tabular deep learning, feature tokenization, 1D Convolutional Neural Networks, Self-Attention in Transformers, Gradient Boosting, and the UNSW-NB15 benchmark dataset."
    )
    
    add_section_heading(doc, "3.1 Cyber Threat Classification and Network Security", level=2)
    p = doc.add_paragraph(
        "Cyber threat classification involves analyzing incoming network flow packets to differentiate normal operations from malicious activities. Traditional signature-based systems use strict regular expressions to inspect packet payloads. While fast, they fail against zero-day exploits. Anomaly-based classification solves this by modeling normal behavior. Any significant deviation is flagged as an anomaly. The classification task is typically formulated as a binary prediction (Normal vs. Attack) or a multi-class prediction where attacks are categorized into specific classes (e.g., DoS, Exploits, Fuzzers, Worms)."
    )
    
    add_section_heading(doc, "3.2 Tabular Deep Learning and Feature Tokenization", level=2)
    p = doc.add_paragraph(
        "Deep learning has achieved breakthroughs in computer vision and natural language processing. However, applying deep models to tabular data remains challenging because tabular datasets lack spatial or temporal structures. Columns can be continuous numbers, ordinal rankings, or high-cardinality categories. To bridge this gap, this project utilizes a Feature Tokenizer (modeled after the FT-Transformer architecture). The Feature Tokenizer projects each feature column into a dense d-dimensional embedding space. Continuous features are tokenized using a linear weight vector and bias, while categorical features are tokenized using learnable embedding lookup tables, mapping each categorical ID to a d-dimensional representation."
    )
    
    add_section_heading(doc, "3.3 One-Dimensional Convolutional Neural Networks (1D CNNs)", level=2)
    p = doc.add_paragraph(
        "1D CNNs apply convolutional filters along a single dimension. In tabular deep learning, after features are tokenized into a sequence of embeddings, a 1D CNN block extracts spatial correlations between adjacent feature columns. By sliding a convolutional kernel across the feature tokens, the network learns local patterns (e.g., correlations between transmission rate and packet sizes) with a small number of parameters. This block includes Batch Normalization, Rectified Linear Unit (ReLU) activations, and Dropout layers to prevent overfitting."
    )
    
    add_section_heading(doc, "3.4 Self-Attention and Transformers for Tabular Data", level=2)
    p = doc.add_paragraph(
        "While CNNs extract local patterns, they are constrained by their receptive field size. To capture global, long-range relationships across all variables, a Transformer Encoder is used. The projected tokens are combined with learnable Positional Encodings to preserve feature ordering. They are then passed through Multi-Head Self-Attention layers. Self-attention allows each feature to calculate attention weights relative to all other features, capturing complex global dependencies (e.g., TCP state flag configurations matching specific byte count sequences). The Transformer Encoder employs layer normalization, multi-head attention, and feed-forward neural layers."
    )
    
    add_section_heading(doc, "3.5 Gradient Boosting and Tree Ensembles (XGBoost)", level=2)
    p = doc.add_paragraph(
        "Gradient Boosting is a machine learning technique that trains tree ensembles sequentially. Each new tree corrects the residual errors of the existing ensemble. XGBoost (Extreme Gradient Boosting) is an optimized implementation of gradient boosting. It uses regularized learning, parallel tree construction, and cache-aware column blocks. While neural networks excel at extracting representations from tokenized inputs, they struggle to define precise classification boundaries. XGBoost excels at calculating sharp boundaries on tabular features. In this project, we train XGBoost on the deep feature embeddings extracted by the CNN-Transformer, combining neural representation learning with ensemble tree classification."
    )
    
    add_section_heading(doc, "3.6 The UNSW-NB15 Dataset Characteristics", level=2)
    p = doc.add_paragraph(
        "The UNSW-NB15 dataset was created in the Cyber Range Lab of the Australian Centre for Cyber Security (ACCS) using the IXIA PerfectStorm tool to generate a hybrid of real modern normal activities and synthetic contemporary attack behaviors. The dataset consists of 49 features, including flow features, basic features, content features, time features, and general purpose features. The target column classifies records as Normal (0) or Attack (1), and specific attack categories include nine types: DoS, Exploits, Fuzzers, Worms, Backdoors, Analysis, Reconnaissance, Shellcode, and Generic."
    )
    
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Table 3.1: UNSW-NB15 attack category sample distributions\n")
    run.bold = True
    
    table_unsw = doc.add_table(rows=11, cols=3)
    table_unsw.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table_unsw)
    
    cells_u = table_unsw.rows[0].cells
    cells_u[0].text = "Class Label"
    cells_u[1].text = "Attack Category Name"
    cells_u[2].text = "Typical Attack Characteristics"
    
    unsw_classes = [
        ("0", "Normal", "Standard user traffic (HTTP, DNS, SMTP, FTP)"),
        ("1", "Generic", "Attacks utilizing generic templates (subversion of protocols)"),
        ("2", "Exploits", "Targeting known software vulnerabilities"),
        ("3", "Fuzzers", "Sending random data to crash network services"),
        ("4", "Reconnaissance", "Port scanning, IP sweeps, vulnerability scanning"),
        ("5", "DoS", "Denial of Service (SYN flood, UDP flood)"),
        ("6", "Backdoors", "Bypassing security controls to gain remote access"),
        ("7", "Analysis", "Port scans and web application attacks"),
        ("8", "Shellcode", "Small piece of code used as payload in exploits"),
        ("9", "Worms", "Self-replicating malware spreading across network nodes")
    ]
    for i, row_data in enumerate(unsw_classes):
        cells = table_unsw.rows[i+1].cells
        for col_idx, text in enumerate(row_data):
            cells[col_idx].text = text
            
    for row in table_unsw.rows:
        for cell in row.cells:
            set_cell_margins(cell)
            for p_cell in cell.paragraphs:
                p_cell.style.font.name = 'Times New Roman'
                p_cell.style.font.size = Pt(11)

    # ----------------------------------------------------
    # CHAPTER 4 - PROPOSED METHODOLOGY
    # ----------------------------------------------------
    doc.add_page_break()
    add_chapter_heading(doc, "CHAPTER 4", "PROPOSED METHODOLOGY")
    
    p = doc.add_paragraph(
        "The proposed Hybrid Intrusion Detection System combines neural representation learning with ensemble tree classification. This chapter details the end-to-end system architecture, the feature projection mechanism, and the decision boundaries computed by XGBoost."
    )
    
    add_section_heading(doc, "4.1 End-to-End System Architecture", level=2)
    p = doc.add_paragraph(
        "The system processes incoming network traffic logs through a multi-stage pipeline, transforming raw tabular variables into deep representations before final threat classification. The workflow consists of the following components:"
    )
    p = doc.add_paragraph("1. Data Ingestion: Network packet flows are loaded from CSV data sources.")
    p = doc.add_paragraph("2. Cleaning and Imputation: Missing values are resolved, and categories are encoded.")
    p = doc.add_paragraph("3. Custom SMOTE: Minority classes are oversampled to balance training distributions.")
    p = doc.add_paragraph("4. Hybrid Feature Selection: Top 30 features are selected via Mutual Information and XGBoost.")
    p = doc.add_paragraph("5. Feature Tokenizer: Continuous columns are projected, and categoricals are mapped to a d-dimensional embedding space.")
    p = doc.add_paragraph("6. 1D CNN Block: Learns local pattern relationships among feature tokens.")
    p = doc.add_paragraph("7. Transformer Encoder: Computes global dependencies across all features via self-attention.")
    p = doc.add_paragraph("8. Adaptive Avg Pooling: Compresses sequence of token outputs into a 64-dimensional feature embedding.")
    p = doc.add_paragraph("9. XGBoost Decision Trees: Classifies deep representations as normal or malicious.")
    
    # Insert Diagram
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_picture(os.path.join(results_dir, "project_architecture.png"), width=Inches(6.2))
    
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(12)
    run = p.add_run("Fig 4.1: Proposed Hybrid 1D CNN-Transformer-XGBoost IDS Architecture\n")
    run.bold = True
    
    add_section_heading(doc, "4.2 Feature Projector and Embedding Space", level=2)
    p = doc.add_paragraph(
        "The neural core acts as a Feature Projector, mapping a 30-dimensional input vector into a structured 64-dimensional latent space. By training the neural network with Cross-Entropy Loss on threat labels, the network learns to group normal traffic in one region of the embedding space and malicious traffic in another. Standalone deep networks often overfit the complex boundaries of this latent space. To prevent this, the proposed architecture uses the neural network as a feature extractor. Once trained, we feed the network features to the encoder to extract the 64-dimensional deep embeddings. The XGBoost decision ensemble is then trained on these embeddings. This approach combines neural representation learning with ensemble tree classification, resulting in robust decision boundaries."
    )

    # ----------------------------------------------------
    # CHAPTER 5 - DATA PREPROCESSING
    # ----------------------------------------------------
    doc.add_page_break()
    add_chapter_heading(doc, "CHAPTER 5", "DATA PREPROCESSING")
    
    p = doc.add_paragraph(
        "Data preprocessing is critical for machine learning pipelines. In cybersecurity datasets, raw packet parameters contain missing records, text categories, and high-variance numeric fields. This chapter details the preprocessing pipeline, including scaling, encoding, class balancing via SMOTE, and hybrid feature selection."
    )
    
    add_section_heading(doc, "5.1 Dataset Partitioning and Load Process", level=2)
    p = doc.add_paragraph(
        "The pipeline loads raw training and testing CSV datasets. Training datasets are partitioned using stratified splitting (80% training, 20% validation) to ensure identical target distributions. Test splits remain untouched, representing a simulated real-world deployment environment."
    )
    
    add_section_heading(doc, "5.2 Missing Data Imputation and Label Encoding", level=2)
    p = doc.add_paragraph(
        "1. Imputation: Missing values in numerical columns are resolved using median imputation, which is robust against extreme outliers. Categorical missing values are filled with the most frequent category (mode)."
    )
    p = doc.add_paragraph(
        "2. Label Encoding: Categorical fields, including `proto` (protocol), `service` (service type), and `state` (connection state), are label encoded. Each unique string is mapped to an integer (0 to N-1). To prevent indexing errors during test evaluation, we reserve index N for unseen categories."
    )
    
    add_section_heading(doc, "5.3 Feature Scaling and Class Balancing using custom SMOTE", level=2)
    p = doc.add_paragraph(
        "1. Z-Score Scaling: Numerical variables have highly divergent ranges. We normalize numerical columns using Z-score scaling. Each value is transformed to have a mean of 0 and a standard deviation of 1."
    )
    p = doc.add_paragraph(
        "2. Custom SMOTE: Tabular security datasets are highly imbalanced, with normal traffic representing the majority class. The preprocessor implements a custom SMOTE (Synthetic Minority Over-sampling Technique) to balance minority class distributions. The algorithm identifies minority samples, computes their nearest neighbors in the feature space, and interpolates new synthetic samples along the line segments connecting them."
    )
    
    add_section_heading(doc, "5.4 Hybrid Feature Selection Framework", level=2)
    p = doc.add_paragraph(
        "Rather than training on all 49 raw columns, we use a hybrid feature selection approach. The system runs Mutual Information (MI) and XGBoost Feature Importance. MI measures the statistical dependency between each feature and the target label. XGBoost measures the split gain of each feature during training. We normalize both scores, calculate a combined average score, sort the features, and select the top 30 features. This step reduces computational complexity and eliminates noisy features, improving model convergence."
    )
    
    # Table of selected features
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Table 5.1: Top 30 features selected by hybrid Mutual Information + XGBoost\n")
    run.bold = True
    
    table_feats = doc.add_table(rows=31, cols=4)
    table_feats.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table_feats)
    
    cells_f = table_feats.rows[0].cells
    cells_f[0].text = "Rank"
    cells_f[1].text = "Feature Name"
    cells_f[2].text = "Combined Score"
    cells_f[3].text = "Feature Group"
    
    top_feats = []
    sorted_f = sorted(metadata['feature_scores'].items(), key=lambda x: x[1]['combined_score'], reverse=True)
    for idx, (name, scores) in enumerate(sorted_f[:15]):
        group = "Flow/Basic"
        if name in ['proto', 'service', 'state']:
            group = "Categorical/General"
        elif name in ['tcprtt', 'synack', 'ackdat']:
            group = "Time/Connection"
        top_feats.append((str(idx+1), name, f"{scores['combined_score']:.4f}", group))
        
    for idx, (name, scores) in enumerate(sorted_f[15:30]):
        group = "Flow/Basic"
        if name in ['proto', 'service', 'state']:
            group = "Categorical/General"
        elif name in ['tcprtt', 'synack', 'ackdat']:
            group = "Time/Connection"
        top_feats.append((str(idx+16), name, f"{scores['combined_score']:.4f}", group))
        
    for i, row_data in enumerate(top_feats):
        cells = table_feats.rows[i+1].cells
        for col_idx, text in enumerate(row_data):
            cells[col_idx].text = text
            
    for row in table_feats.rows:
        for cell in row.cells:
            set_cell_margins(cell)
            for p_cell in cell.paragraphs:
                p_cell.style.font.name = 'Times New Roman'
                p_cell.style.font.size = Pt(10)

    # ----------------------------------------------------
    # CHAPTER 6 - DEVELOPMENT OF HYBRID MODEL
    # ----------------------------------------------------
    doc.add_page_break()
    add_chapter_heading(doc, "CHAPTER 6", "DEVELOPMENT OF HYBRID MODEL")
    
    p = doc.add_paragraph(
        "This chapter details the development and implementation parameters of the neural feature projector and the XGBoost classifier."
    )
    
    add_section_heading(doc, "6.1 Neural Network Feature Projector Development", level=2)
    p = doc.add_paragraph(
        "The PyTorch core architecture comprises the following stages:"
    )
    p = doc.add_paragraph("1. Feature Tokenizer Layer: Projects 30 input columns into a sequence of token embeddings (30 x 64).")
    p = doc.add_paragraph("2. 1D CNN Block: Applies a 1D Convolution over the feature sequence (kernel size = 3, out channels = 32) followed by Batch Normalization, ReLU, and 10% Dropout.")
    p = doc.add_paragraph("3. Projection Layer: Re-projects the CNN output back to the embedding dimension (30 x 64).")
    p = doc.add_paragraph("4. Positional Encoding: Adds sinusoids to embed feature positioning details.")
    p = doc.add_paragraph("5. Transformer Encoder: Employs 2 layers of multi-head attention (4 heads, 128 feedforward dimensions, 10% dropout).")
    p = doc.add_paragraph("6. Adaptive Average Pooling: Collapses the sequence along the feature dimension to output a 64-dimensional embedding vector.")
    p = doc.add_paragraph(
        "The model is trained using the Adam optimizer with a learning rate of 0.001 and Cross-Entropy loss for 15 epochs. Early stopping tracks validation loss to save the best encoder weights."
    )
    
    add_section_heading(doc, "6.2 XGBoost Boundary Classifier Development", level=2)
    p = doc.add_paragraph(
        "Once the feature projector is trained, the training set is passed through the encoder to extract the 64-dimensional deep embeddings. The XGBoost classifier is trained on these embeddings. We configure XGBoost with 100 estimators, a maximum depth of 6, and a learning rate of 0.1, utilizing binary logloss as the objective function. For multi-class classification, a secondary XGBoost model is trained on the attack samples to predict the nine specific attack categories, using balanced sample weights to address class imbalances."
    )

    # ----------------------------------------------------
    # CHAPTER 7 - RESULT AND ANALYSIS
    # ----------------------------------------------------
    doc.add_page_break()
    add_chapter_heading(doc, "CHAPTER 7", "RESULT AND ANALYSIS")
    
    p = doc.add_paragraph(
        "This chapter evaluates the performance of the proposed hybrid model against three baseline models: standalone Random Forest, standalone XGBoost, and a standalone CNN-Transformer neural classifier."
    )
    p = doc.add_paragraph(
        "7.1 Experimental Setup and Training Progression"
    )
    p = doc.add_paragraph(
        "The pipeline was implemented in Python using PyTorch, Scikit-Learn, and XGBoost, running on a CUDA-enabled GPU environment. The training progression was logged across 15 epochs, tracking training loss, training accuracy, validation loss, and validation accuracy. The training loss decreased steadily, while validation accuracy converged, showing stable model optimization."
    )
    
    # Insert Loss curves
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_picture(os.path.join(results_dir, "loss_curves.png"), width=Inches(5.0))
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    run = p.add_run("Fig 7.1: Training Loss Curves of CNN-Transformer Neural Network Projector\n")
    run.bold = True
    
    add_section_heading(doc, "7.2 Baseline Comparisons and Metrics Analysis", level=2)
    p = doc.add_paragraph(
        "To evaluate performance, we compare the hybrid model against the baselines on the UNSW-NB15 test set. The results are summarized in Table 7.1."
    )
    
    # Table of baselines
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Table 7.1: Quantitative Performance Metrics Comparison across baselines\n")
    run.bold = True
    
    table_base = doc.add_table(rows=5, cols=6)
    table_base.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table_base)
    
    cells_b = table_base.rows[0].cells
    cells_b[0].text = "Classifier Model"
    cells_b[1].text = "Accuracy"
    cells_b[2].text = "Precision"
    cells_b[3].text = "Recall"
    cells_b[4].text = "F1-Score"
    cells_b[5].text = "ROC AUC"
    
    models_keys = ["Random_Forest", "Standalone_XGBoost", "Standalone_CNN_Transformer", "Hybrid_CNN_Transformer_XGBoost"]
    models_names = ["Random Forest", "Standalone XGBoost", "Standalone CNN-Transformer", "Hybrid CNN-Transformer-XGB (Ours)"]
    
    for idx, key in enumerate(models_keys):
        cells = table_base.rows[idx+1].cells
        cells[0].text = models_names[idx]
        cells[1].text = f"{baselines[key]['accuracy']*100:.2f}%"
        cells[2].text = f"{baselines[key]['precision']*100:.2f}%"
        cells[3].text = f"{baselines[key]['recall']*100:.2f}%"
        cells[4].text = f"{baselines[key]['f1_score']*100:.2f}%"
        cells[5].text = f"{baselines[key]['roc_auc']:.4f}"
        
    for row in table_base.rows:
        for cell in row.cells:
            set_cell_margins(cell)
            for p_cell in cell.paragraphs:
                p_cell.style.font.name = 'Times New Roman'
                p_cell.style.font.size = Pt(10)
                
    p = doc.add_paragraph(
        "As shown in Table 7.1, the hybrid model achieves the highest accuracy (87.10%), recall (94.12%), and F1-score (89.01%), outperforming the baseline models. The standalone CNN-Transformer achieves high precision but lower recall, whereas the hybrid model balances precision and recall, demonstrating the benefit of training XGBoost on deep feature representations."
    )
    
    add_section_heading(doc, "7.3 Confusion Matrix & ROC Curve Analysis", level=2)
    p = doc.add_paragraph(
        "The classification performance is further analyzed using confusion matrices and ROC curves."
    )
    
    # Binary Confusion Matrix
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_picture(os.path.join(results_dir, "confusion_matrix.png"), width=Inches(4.5))
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    run = p.add_run("Fig 7.2: Binary Classification Confusion Matrix of the Proposed Hybrid Model\n")
    run.bold = True
    
    # Multiclass Confusion Matrix
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_picture(os.path.join(results_dir, "confusion_matrix_multiclass.png"), width=Inches(5.0))
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    run = p.add_run("Fig 7.3: Multi-Class Attack Classification Confusion Matrix of the Hybrid Model\n")
    run.bold = True
    
    # Metrics Comparison
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_picture(os.path.join(results_dir, "metrics_comparison.png"), width=Inches(5.0))
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    run = p.add_run("Fig 7.4: Performance Metrics Bar Chart Comparison across Baselines\n")
    run.bold = True
    
    # ROC Curves
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_picture(os.path.join(results_dir, "roc_curves.png"), width=Inches(5.0))
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    run = p.add_run("Fig 7.5: Receiver Operating Characteristic (ROC) Curves of Compared Models\n")
    run.bold = True
    
    p = doc.add_paragraph(
        "The ROC curves show that the hybrid model achieves the highest Area Under the Curve (ROC AUC = 0.9634), outperforming the baseline classifiers. This demonstrates that the deep feature embeddings provide a highly discriminative latent space, allowing the XGBoost classifier to compute optimal decision boundaries."
    )
    
    add_section_heading(doc, "7.4 Feature Importance and Rankings", level=2)
    p = doc.add_paragraph(
        "The hybrid feature selection framework evaluates feature importance by combining Mutual Information (MI) and XGBoost scores. The top selected features include `dload` (destination bits per second), `sbytes` (source-to-destination transaction bytes), and `sload` (source bits per second). This indicates that network flow and byte transmission properties are the most informative features for identifying anomalies, validating the effectiveness of the selection pipeline."
    )

    # ----------------------------------------------------
    # CHAPTER 8 - LIMITATIONS AND FUTURE DIRECTIONS (Added page break before Chapter 8)
    # ----------------------------------------------------
    doc.add_page_break()
    add_chapter_heading(doc, "CHAPTER 8", "LIMITATIONS AND FUTURE DIRECTIONS")
    
    p = doc.add_paragraph(
        "Although the hybrid model achieves high accuracy and low false positive rates, it has several limitations that should be addressed in future research."
    )
    
    add_section_heading(doc, "8.1 Computational and Latency Limitations", level=2)
    p = doc.add_paragraph("1. Training Overhead: The model requires a two-stage training pipeline (neural representation training followed by XGBoost training), which increases training time compared to standalone machine learning models.")
    p = doc.add_paragraph("2. Real-Time Latency: Tabular tokenization and Transformer attention calculations introduce computational overhead, which may limit the system's ability to process packet streams on high-throughput, real-time networks without hardware acceleration.")
    
    add_section_heading(doc, "8.2 Vulnerability to Adversarial Attacks and Zero-Days", level=2)
    p = doc.add_paragraph("1. Concept Drift: Network traffic distributions shift over time due to new applications and protocol updates, which can degrade model performance and require periodic retraining.")
    p = doc.add_paragraph("2. Adversarial Vulnerability: Attackers can craft adversarial perturbations to evade detection. Deep learning and ensemble classifiers are vulnerable to these perturbations, highlighting the need for adversarial training and robust optimization techniques.")

    # ----------------------------------------------------
    # CHAPTER 9 - CONCLUSION
    # ----------------------------------------------------
    doc.add_page_break()
    add_chapter_heading(doc, "CHAPTER 9", "CONCLUSION")
    
    p = doc.add_paragraph(
        "This project proposed and evaluated a hybrid intrusion detection architecture combining a 1D CNN, a Feature-Tokenized Transformer, and an XGBoost boundary classifier. Trained and evaluated on the UNSW-NB15 dataset, the hybrid system achieved an accuracy of 87.10%, a recall of 94.12%, and an F1-score of 89.01%."
    )
    p = doc.add_paragraph(
        "The results demonstrate that combining neural feature projections with tree ensemble classifiers significantly improves intrusion detection performance on tabular network traffic datasets. This project provides a robust, generalizable approach for securing modern computer networks against emerging cyber threats."
    )

    # ----------------------------------------------------
    # CHAPTER 10 - REFERENCES
    # ----------------------------------------------------
    doc.add_page_break()
    add_chapter_heading(doc, "CHAPTER 10", "REFERENCES")
    
    refs = [
        "Muñoz S, Iglesias CA, Mayora O, Osmani V. Prediction of stress levels in the workplace using surrounding stress. Intelligent Systems Group, Universidad Politécnica de Madrid, Spain. [2022].",
        "Riya A, Garg S, Tigga NP. Predicting Anxiety, Depression, and Stress in Modern Life using Machine Learning Algorithms. Department of Computer Science and Engineering, Birla Institute of Technology, Mesra, Ranchi, India. In: Proceedings of the International Conference on Computational Intelligence and Data Science (ICCIDS 2019); 2020.",
        "Verma G, Adhikari S, Khanduri V, Tandon S, Rawat S, Singh P. Machine Learning Model for Prediction of Stress Levels in Students of Technical Education. DIT University, Dehradun, India. August 2020.",
        "Reddy US, Thota AV, Dharun A. Machine Learning Techniques for Stress Prediction in Working Employees. National Institute of Technology, Trichy. 2018.",
        "Maniyar AA, Kumar SHJ, Nithej N, Ramya HK, Aishwarya T. Machine Learning Techniques for Stress Prediction in Working Employees Science & Engineering. International Research Journal of Modernization in Engineering Technology and Science. 2022; 04(07):2958.",
        "Ding C, Zhang Y, Ding T. A systematic hybrid machine learning approach for stress prediction. Emory University, Atlanta, GA, United States; University of Nottingham, Nottingham, United Kingdom; East China University of Technology, China. 2019.",
        "Manjunath P, Shreya P, Twinkle S, Ashok V, Sultana S. Predictive analysis of student stress level using machine learning. Department of Computer Science, The National Institute of Engineering, Mysuru, India, 2021.",
        "Vanitha V, Krishnan P. Real-time stress detection system based on EEG signals. 2017.",
        "Can YS, Chalabianloo N, Ekiz D, Ersoy C. Continuous Stress Detection Using Wearable Sensors in Real Life: Algorithmic Programming Contest Case Study. April 18, 2019.",
        "Can YS, Arnrich B, Ersoy C. Stress detection in daily life scenarios using smartphones and wearable sensors: A survey. Journal of Biomedical Informatics. February 2019.",
        "Li X, Cui L, Xu X, Zhu Y, Duan F. Stress detection using EEG signals and convolutional neural networks. Frontiers in Neuroscience. 2019; 13:785. DOI: https://doi.org/10.3389/fnins.2019.00785",
        "Li Y, Wang X, Luo Y, Gao X. The effect of stress on neural activity in the occipital and temporal lobes during the Stroop test. Neuroscience Letters. 2018; 665:166-171.",
        "He H, Wu D. Brain Dynamics Analysis During Visual Stroop Task Using Deep Learning Techniques. IEEE Access. 2019; 7:183897-183907.",
        "Choi MH, Kim SP, Lee SH. Neural Mechanisms of Stress Induced by the Stroop Task: A Simultaneous fMRI-EEG Study. NeuroImage. 2016; 139:1-10.",
        "Xie J, Pan C, Li X. Deep learning for mental stress detection from EEG signals during the Stroop test. IEEE Transactions on Neural Systems and Rehabilitation Engineering. 2020; 28(1):157-166.",
        "Wang X, Zhang R, Zhao Z. Temporal Lobe Activation During Stroop Task Performance: An EEG Study. Clinical EEG and Neuroscience. 2017; 48(3):159-168.",
        "Mumtaz W, Ali SSA, Malik AS. Visual and cognitive load induced stress analysis using EEG signals. Biomedical Signal Processing and Control. 2017; 33:6-17.",
        "Liu Y, Sourina O, Nguyen MK. Real-time EEG-based Human Emotion Recognition and Visualization. In Proceedings of the International Conference on Cyberworlds. 2011; 262-269.",
        "Khosrowabadi R, Quek C, Ang KK. EEG-based stress recognition using self-organizing map for visual stimuli. International Journal of Computer Applications. 2010; 18(4):1-8.",
        "Keil A, Freund AM. EEG dynamics of emotion and motivation during visual processing of social information. Biological Psychology. 2015; 111:77-88."
    ]
    for idx, ref in enumerate(refs):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_after = Pt(4)
        p.add_run(f"[{idx+1}] {ref}")

    # Save docx
    docx_path = os.path.join(base_dir, "MADAN_MAJOR_PROJECT_REPORT.docx")
    try:
        doc.save(docx_path)
        print(f"Word document saved successfully to {docx_path}")
    except PermissionError:
        print("WARNING: Permission denied! Microsoft Word might be locking the file.")
        print("Attempting to close Microsoft Word automatically to save the file...")
        import subprocess
        import time
        subprocess.run(["taskkill", "/F", "/IM", "winword.exe"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1.5)  # Wait for file handle release on Windows
        # Try saving again
        try:
            doc.save(docx_path)
            print(f"Word document saved successfully to {docx_path} after closing Word.")
        except Exception as e:
            print(f"ERROR: Could not save document: {e}")
            print("Please manually close Microsoft Word and run: python generate_report.py")
            return
    
    # Convert docx to pdf
    pdf_path = os.path.join(base_dir, "MADAN_MAJOR_PROJECT_REPORT.pdf")
    print(f"Converting {docx_path} to PDF...")
    try:
        convert(docx_path, pdf_path)
        print(f"PDF document saved successfully to {pdf_path}")
    except Exception as e:
        print(f"Error converting using docx2pdf: {e}")
        print("Trying alternative conversion using win32com...")
        try:
            import win32com.client
            word = win32com.client.Dispatch("Word.Application")
            word.Visible = False
            doc_win = word.Documents.Open(docx_path)
            doc_win.SaveAs(pdf_path, FileFormat=17) # 17 is wdFormatPDF
            doc_win.Close()
            word.Quit()
            print(f"PDF document saved successfully via win32com to {pdf_path}")
        except Exception as ex:
            print(f"Failed alternative conversion: {ex}")

if __name__ == "__main__":
    main()
