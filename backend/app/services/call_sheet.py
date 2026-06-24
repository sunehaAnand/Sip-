import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.models.crew_assignment import CrewAssignment
from app.models.show_brief import ShowBrief


def generate_call_sheet_pdf(show_brief: ShowBrief, assignments: list[CrewAssignment]) -> bytes:
    """Pure-Python PDF generation (reportlab) — see POL-SIP-036 commit for
    why this isn't WeasyPrint: WeasyPrint needs native GTK/Pango/Cairo
    libraries unavailable on the native Windows dev venv used for every
    other ticket's tests.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    elements = [
        Paragraph(f"Call Sheet: {show_brief.title}", styles["Title"]),
        Paragraph(f"Episode {show_brief.episode_number}", styles["Normal"]),
        Spacer(1, 0.25 * inch),
    ]

    table_data = [
        ["Crew Member", "Role", "Call Time", "Wrap Time", "Location", "Contact", "Confirmed"]
    ]
    for assignment in assignments:
        table_data.append(
            [
                assignment.crew_member_name,
                assignment.role.value.replace("_", " ").title(),
                assignment.call_time.strftime("%Y-%m-%d %H:%M"),
                assignment.wrap_time.strftime("%Y-%m-%d %H:%M"),
                assignment.location,
                assignment.crew_member_contact,
                "Yes" if assignment.confirmed else "No",
            ]
        )

    table = Table(table_data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
            ]
        )
    )
    elements.append(table)

    doc.build(elements)
    return buffer.getvalue()
