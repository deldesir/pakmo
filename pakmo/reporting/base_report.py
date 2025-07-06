from flask import current_app
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
# from PIL import Image # Optional: if planning to handle logo image properties directly

# Common styles (can be expanded)
STYLES = getSampleStyleSheet()
NORMAL_STYLE = STYLES['Normal']
HEADING1_STYLE = STYLES['h1']
HEADING2_STYLE = STYLES['h2']

# Custom styles
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.colors import black

STYLES.add(ParagraphStyle(name='SmallNormal',
                          parent=NORMAL_STYLE,
                          fontSize=8,
                          leading=10,
                          alignment=TA_LEFT))

STYLES.add(ParagraphStyle(name='SmallBold',
                          parent=STYLES['SmallNormal'],
                          fontName='Helvetica-Bold'))

STYLES.add(ParagraphStyle(name='SmallNormalItalic',
                          parent=STYLES['SmallNormal'],
                          fontName='Helvetica-Oblique'))

# Add more styles as needed, e.g., for tables
# STYLES.add(ParagraphStyle(name='TableContent', parent=NORMAL_STYLE, fontSize=10))
# STYLES.add(ParagraphStyle(name='TableHeader', parent=STYLES['Heading4'], fontSize=10, alignment=TA_CENTER))


# Standard page width and margins for PDF (example)
PDF_PAGE_WIDTH = 8.5 * inch
PDF_PAGE_HEIGHT = 11 * inch
PDF_LEFT_MARGIN = 0.75 * inch
PDF_RIGHT_MARGIN = 0.75 * inch
PDF_TOP_MARGIN = 0.75 * inch
PDF_BOTTOM_MARGIN = 0.75 * inch

class ReportGeneratorBase:
    def __init__(self, title="Report"):
        self.title = title
        # Attempt to get logo path from app config; ensure it's an absolute path or resolvable by ReportLab/Docx
        # For instance, if 'instance/logo.png', Flask's instance_path can be used.
        # logo_config = current_app.config.get('APP_LOGO_PATH_FOR_REPORTS')
        # if logo_config and not os.path.isabs(logo_config):
        #     self.logo_path = os.path.join(current_app.instance_path, logo_config)
        # else:
        #     self.logo_path = logo_config
        # For simplicity now, assuming config provides a usable path or it's handled by caller.
        self.logo_path = current_app.config.get('APP_LOGO_PATH_FOR_REPORTS')


    def _add_header_footer_pdf(self, canvas, doc):
        # Basic example for PDF headers/footers using ReportLab canvas
        canvas.saveState()

        # Footer
        footer_text = f"Page {doc.page} - {self.title}"
        canvas.setFont(NORMAL_STYLE.fontName, NORMAL_STYLE.fontSize)
        canvas.drawString(PDF_LEFT_MARGIN, PDF_BOTTOM_MARGIN * 0.5, footer_text)

        # Header
        header_text = self.title
        canvas.setFont(HEADING2_STYLE.fontName, HEADING2_STYLE.fontSize) # Using a slightly smaller heading for header

        if self.logo_path:
            try:
                from reportlab.platypus.flowables import Image as RLImage
                # Ensure the logo path is correct and accessible.
                # Example assumes logo is 1 inch wide, 0.5 inch high. Adjust as needed.
                # logo_img = RLImage(self.logo_path, width=1*inch, height=0.5*inch)
                # logo_x = PDF_PAGE_WIDTH - PDF_RIGHT_MARGIN - 1*inch # Position from right
                # logo_y = PDF_PAGE_HEIGHT - PDF_TOP_MARGIN - 0.5*inch # Position from top
                # logo_img.drawOn(canvas, logo_x, logo_y)
                # If logo is present, title might be placed differently or omitted if logo contains it.
                # For now, just draw title on left.
                canvas.drawString(PDF_LEFT_MARGIN, PDF_PAGE_HEIGHT - PDF_TOP_MARGIN + 0.25*inch, header_text)
            except ImportError:
                current_app.logger.warning("ReportLab Image flowable could not be imported. Skipping logo in PDF header.")
                canvas.drawString(PDF_LEFT_MARGIN, PDF_PAGE_HEIGHT - PDF_TOP_MARGIN + 0.25*inch, header_text)
            except Exception as e:
                current_app.logger.warning(f"Could not load or draw logo for PDF report: {e}. Path: {self.logo_path}")
                canvas.drawString(PDF_LEFT_MARGIN, PDF_PAGE_HEIGHT - PDF_TOP_MARGIN + 0.25*inch, header_text)
        else:
             canvas.drawString(PDF_LEFT_MARGIN, PDF_PAGE_HEIGHT - PDF_TOP_MARGIN + 0.25*inch, header_text)

        canvas.restoreState()

    def _add_header_docx(self, document):
        # Example for DOCX header
        if not document.sections:
            current_app.logger.warning("No sections found in DOCX document to add header.")
            return

        header = document.sections[0].header
        if not header.paragraphs:
            p = header.add_paragraph()
        else:
            p = header.paragraphs[0]

        p.text = f"\t{self.title}" # Add tabs for potential centering or right alignment with logo
        p.style = 'HeaderStyle' # Assuming a 'HeaderStyle' is defined in the template or default styles

        if self.logo_path:
            try:
                from docx.shared import Inches
                # This requires the image file to be accessible by the server at generation time.
                # p.add_run().add_picture(self.logo_path, width=Inches(1.0))
                # For now, as a placeholder text since direct image embedding needs care:
                p.add_run(f" (Logo: {self.logo_path})")
            except ImportError:
                 current_app.logger.warning("python-docx 'Inches' could not be imported. Skipping logo in DOCX header.")
            except Exception as e:
                current_app.logger.warning(f"Could not add logo to DOCX report: {e}. Path: {self.logo_path}")

    # More common utilities can be added here, e.g., table styling helpers
    def create_styled_table(self, data, col_widths=None):
        # from reportlab.platypus import Table, TableStyle
        # from reportlab.lib import colors
        # table = Table(data, colWidths=col_widths)
        # style = TableStyle([
        #     ('BACKGROUND', (0, 0), (-1, 0), colors.grey), # Header row
        #     ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        #     ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        #     ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'), # Header font
        #     ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        #     ('BACKGROUND', (0, 1), (-1, -1), colors.beige), # Data rows
        #     ('GRID', (0,0), (-1,-1), 1, colors.black)
        # ])
        # table.setStyle(style)
        # return table
        pass # Placeholder for actual implementation

    # Placeholder for actual report generation methods
    def generate_pdf_report(self, data):
        # Example:
        # from io import BytesIO
        # from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        # buffer = BytesIO()
        # doc = SimpleDocTemplate(buffer, pagesize=(PDF_PAGE_WIDTH, PDF_PAGE_HEIGHT),
        #                         leftMargin=PDF_LEFT_MARGIN, rightMargin=PDF_RIGHT_MARGIN,
        #                         topMargin=PDF_TOP_MARGIN, bottomMargin=PDF_BOTTOM_MARGIN)
        # story = [Paragraph("Sample Report Content - PDF", NORMAL_STYLE)]
        # doc.build(story, onFirstPage=self._add_header_footer_pdf, onLaterPages=self._add_header_footer_pdf)
        # buffer.seek(0)
        # return buffer
        raise NotImplementedError("PDF generation method not implemented.")

    def generate_docx_report(self, data):
        # Example:
        # from docx import Document
        # document = Document()
        # self._add_header_docx(document)
        # document.add_heading(self.title, level=1)
        # document.add_paragraph("Sample Report Content - DOCX")
        # # Save to a BytesIO buffer
        # from io import BytesIO
        # buffer = BytesIO()
        # document.save(buffer)
        # buffer.seek(0)
        # return buffer
        raise NotImplementedError("DOCX generation method not implemented.")
