from pathlib import Path

from schemas.thesis.thesis import ThesisResponse


def get_thesis_pdf_path(thesis: ThesisResponse) -> str:
    if thesis.pdf_path is None:
        msg = "Without a PDF of the thesis."
        raise ValueError(msg)

    pdf_path = thesis.absolute_pdf_path
    if not pdf_path or not Path(pdf_path).exists():
        msg = "Cannot find the PDF of the thesis."
        raise FileNotFoundError(msg)

    return pdf_path
