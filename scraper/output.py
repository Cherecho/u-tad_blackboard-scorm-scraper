from __future__ import annotations

import logging
from pathlib import Path

from scraper.config import DEFAULT_PDF_THEME, OutputFormat
from scraper.formats.pdf.themes import PDFTheme
from scraper.models.course_scheme import CourseScheme

logger = logging.getLogger(__name__)


def sanitize_path(path: str | Path) -> Path:
    """Sanitize each component of a path to ensure it is valid on Windows and other OSes.

    Preserves drive letters (e.g. C:) and leading slashes while replacing forbidden characters
    (< > : " | ? *) with hyphens in the directory/file components.
    """
    import re
    p = Path(path)
    parts = list(p.parts)
    if not parts:
        return p

    start_idx = 0
    if parts[0].endswith('\\') or parts[0].endswith('/'):
        start_idx = 1
    elif len(parts[0]) == 2 and parts[0][1] == ':':
        start_idx = 1

    for i in range(start_idx, len(parts)):
        part = parts[i]
        for char in '<>:"|?*':
            part = part.replace(char, '-')
        part = re.sub(r'-+', '-', part)
        parts[i] = part.strip()

    return Path(*parts)


def write_course(
    course: CourseScheme,
    path: str | Path,
    *,
    output_formats: list[OutputFormat] | None = None,
    output_format: OutputFormat | str | None = None,
    pdf_theme: PDFTheme = DEFAULT_PDF_THEME,
) -> None:
    output_dir = sanitize_path(path)
    output_dir.mkdir(parents=True, exist_ok=True)
    assets_dir = output_dir / 'assets'

    if output_formats:
        fmts = output_formats
    elif output_format is not None:
        fmt = (
            output_format
            if isinstance(output_format, OutputFormat)
            else OutputFormat.from_extension(output_format)
        )
        fmts = [fmt]
    else:
        fmts = [OutputFormat.MD]

    lessons_count = sum(len(s.lessons) for s in course.sections)
    for fmt in fmts:
        filename = f'{course.title}.{fmt.extension}'
        safe_filename = ''.join(
            ch if ch.isalnum() or ch in {'.', '-', '_', ' '} else '_' for ch in filename
        ).strip()
        safe_filename = safe_filename.replace('  ', ' ').strip() or f'course.{fmt.extension}'
        output_file = output_dir / safe_filename
        write_file(course, output_file, fmt, assets_dir=assets_dir, pdf_theme=pdf_theme)
        logger.info('Wrote %s lessons to %s', lessons_count, output_file)


def write_file(
    course: CourseScheme,
    output_path: Path,
    fmt: OutputFormat,
    *,
    assets_dir: Path,
    pdf_theme: PDFTheme = DEFAULT_PDF_THEME,
) -> None:
    if fmt == OutputFormat.MD:
        from scraper.formats.md import MDWriter

        MDWriter().write(course, output_path, assets_dir=assets_dir)
    elif fmt == OutputFormat.PDF:
        from scraper.formats.pdf import PDFWriter

        PDFWriter(theme=pdf_theme).write(course, output_path, assets_dir=assets_dir)
    else:
        raise ValueError(f'Unsupported format: {fmt}')
