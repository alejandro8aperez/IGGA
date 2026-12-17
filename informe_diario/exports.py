"""PDF & Excel exports replicating the original Informe Diario layout."""
import os
from io import BytesIO
from urllib.request import urlopen

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.drawing.image import Image as XLImage
from openpyxl.utils import get_column_letter

from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak, Image,
)


# --------------------------------------------------------------------------
# Excel helpers
# --------------------------------------------------------------------------

def _write_cell(ws, row, col, value, font=None, fill=None, alignment=None, border=None, number_format=None):
    cell = ws.cell(row, col, value)
    if font: cell.font = font
    if fill: cell.fill = fill
    if alignment: cell.alignment = alignment
    if border: cell.border = border
    if number_format: cell.number_format = number_format
    return cell


def _merge_and_write(ws, row, col_start, col_end, value, font=None, fill=None, alignment=None, border=None):
    """Merge cells and write value/styles to the anchor (top-left) cell only."""
    ws.merge_cells(start_row=row, start_column=col_start, end_row=row, end_column=col_end)
    return _write_cell(ws, row, col_start, value, font, fill, alignment, border)


def _merge_block(ws, row_start, col_start, row_end, col_end, value, font=None, fill=None, alignment=None, border=None):
    """Style a whole block before merging it (needed to keep borders/fills)."""
    for r in range(row_start, row_end + 1):
        _fill_range(ws, r, col_start, col_end, font=font, fill=fill,
                    alignment=alignment, border=border)
    ws.merge_cells(start_row=row_start, start_column=col_start,
                   end_row=row_end, end_column=col_end)
    return _write_cell(ws, row_start, col_start, value, font, fill, alignment, border)


def _fill_range(ws, row, col_start, col_end, font=None, fill=None, alignment=None, border=None):
    """Pre-fill a range of cells with styles BEFORE merging."""
    for c in range(col_start, col_end + 1):
        _write_cell(ws, row, c, '', font=font, fill=fill, alignment=alignment, border=border)


def _est_height(text, chars_per_line, base=15, line_height=13, cap=180):
    """Excel does not auto-fit merged rows, so estimate their height."""
    lines = 0
    for part in str(text or '').split('\n'):
        lines += max(1, (len(part) + chars_per_line - 1) // chars_per_line)
    return max(base, min(cap, lines * line_height + 2))


def _set_height(ws, row, height):
    ws.row_dimensions[row].height = height


def _firma_bytes(empleado, role):
    """Read the signature uploaded in RRHH, falling back to the role image."""
    firma = getattr(empleado, 'firma', None) if empleado else None
    if firma:
        try:
            path = firma.path
            if path and os.path.isfile(path):
                with open(path, 'rb') as fh:
                    return fh.read()
        except Exception:
            pass
        try:
            url = firma.url
            if url and url.startswith('http'):
                with urlopen(url, timeout=10) as resp:
                    return resp.read()
        except Exception:
            pass
    fallback = os.path.join(os.path.dirname(__file__), 'static', 'informe_diario',
                            'firmas', f'{role}.png')
    if os.path.isfile(fallback):
        with open(fallback, 'rb') as fh:
            return fh.read()
    return None


def _firma_image(data, height=34, max_width=170):
    if not data:
        return None
    try:
        from PIL import Image as PILImage
        with PILImage.open(BytesIO(data)) as source:
            ratio = source.width / source.height
        image = XLImage(BytesIO(data))
        image.height = height
        image.width = round(height * ratio)
        if image.width > max_width:
            image.width = max_width
            image.height = round(max_width / ratio)
        return image
    except Exception:
        return None


# --------------------------------------------------------------------------
# Excel export — the same sections/order as the PDF report
# --------------------------------------------------------------------------

def generar_excel(informe) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = 'INFORME DIARIO'
    ws.sheet_properties.tabColor = '1E3A8A'
    ws.sheet_view.showGridLines = False

    NAVY = '1E3A8A'
    LIGHT_BLUE = 'DBEAFE'
    VERY_LIGHT = 'F8FAFC'
    PALE = 'F1F5F9'
    WHITE = 'FFFFFF'
    BORDER_COLOR = 'CBD5E1'
    MUTED_TEXT = '64748B'
    RAIN_BLUE = '3B82F6'

    title_font = Font(bold=True, size=14, color=NAVY, name='Calibri')
    subtitle_font = Font(size=9, color=MUTED_TEXT, name='Calibri')
    label_font = Font(bold=True, size=8, color='475569', name='Calibri')
    value_font = Font(bold=True, size=10, color='1E293B', name='Calibri')
    section_font = Font(bold=True, size=9, color=WHITE, name='Calibri')
    subhead_font = Font(bold=True, size=10, color=NAVY, name='Calibri')
    body_font = Font(size=9, color='1E293B', name='Calibri')
    body_bold = Font(bold=True, size=9, color='1E293B', name='Calibri')
    muted_font = Font(size=9, color=MUTED_TEXT, italic=True, name='Calibri')
    total_font = Font(bold=True, size=9, color=NAVY, name='Calibri')
    signature_label = Font(bold=True, size=8, color='475569', name='Calibri')
    signature_name = Font(bold=True, size=9, color='1E293B', name='Calibri')
    signature_cargo = Font(size=8, color=MUTED_TEXT, name='Calibri')

    navy_fill = PatternFill('solid', fgColor=NAVY)
    light_blue_fill = PatternFill('solid', fgColor=LIGHT_BLUE)
    light_fill = PatternFill('solid', fgColor=VERY_LIGHT)
    pale_fill = PatternFill('solid', fgColor=PALE)
    white_fill = PatternFill('solid', fgColor=WHITE)
    rain_fill = PatternFill('solid', fgColor=RAIN_BLUE)

    thin = Side(border_style='thin', color=BORDER_COLOR)
    cell_border = Border(left=thin, right=thin, top=thin, bottom=thin)
    underline = Border(bottom=Side(style='medium', color=NAVY))

    center_wrap = Alignment(horizontal='center', vertical='center', wrap_text=True)
    left_wrap = Alignment(horizontal='left', vertical='center', wrap_text=True)
    top_wrap = Alignment(horizontal='left', vertical='top', wrap_text=True)
    center_mid = Alignment(horizontal='center', vertical='center')

    # A:B = labels, C:Z = the 24 hourly slots. Every section uses this grid.
    N = 26
    for c in range(1, N + 1):
        ws.column_dimensions[get_column_letter(c)].width = 12 if c == 1 else (4 if c == 2 else 5.2)

    info_groups = [(1, 2), (3, 12), (13, 16), (17, N)]
    resource_groups = [(1, 12), (13, 14), (15, 18), (19, N)]
    resource_chars = [68, 10, 21, 42]

    def group(ws_row, groups, values, fonts=None, aligns=None, fills=None, heights=None):
        for i, (c1, c2) in enumerate(groups):
            _fill_range(ws, ws_row, c1, c2,
                        font=(fonts[i] if fonts else body_font),
                        fill=(fills[i] if fills else None),
                        alignment=(aligns[i] if aligns else left_wrap),
                        border=cell_border)
            _merge_and_write(ws, ws_row, c1, c2, values[i],
                             font=(fonts[i] if fonts else body_font),
                             fill=(fills[i] if fills else None),
                             alignment=(aligns[i] if aligns else left_wrap),
                             border=cell_border)
        if heights:
            _set_height(ws, ws_row, max(heights))

    def subhead(ws_row, text):
        _fill_range(ws, ws_row, 1, N, font=subhead_font, border=underline)
        _merge_and_write(ws, ws_row, 1, N, text, subhead_font, border=underline)
        _set_height(ws, ws_row, 19)

    def section_bar(ws_row, text):
        _fill_range(ws, ws_row, 1, N, section_font, navy_fill, left_wrap, cell_border)
        _merge_and_write(ws, ws_row, 1, N, text,
                         section_font, navy_fill, left_wrap, cell_border)
        _set_height(ws, ws_row, 19)

    def spacer(ws_row, height=7):
        _set_height(ws, ws_row, height)

    row = 1

    # ── Header: logo + title + status badge ──────────────────────────────────
    logo_path = os.path.join(os.path.dirname(__file__), 'static', 'informe_diario', 'logo.png')
    if os.path.isfile(logo_path):
        try:
            from PIL import Image as PILImage
            logo = XLImage(logo_path)
            with PILImage.open(logo_path) as source:
                ratio = source.width / source.height
            logo.height = 54
            logo.width = round(54 * ratio)
            ws.add_image(logo, 'A1')
        except Exception:
            pass

    badge_font = Font(bold=True, size=9, color=WHITE, name='Calibri')
    status = informe.get_status_display() if hasattr(informe, 'get_status_display') else (informe.status or 'BORRADOR')
    _merge_block(ws, 1, 4, 3, 22, 'LIBRO DIARIO DE OBRA — INTERVENTORÍA',
                 title_font, white_fill, center_wrap)
    _merge_block(ws, 1, 23, 3, N, str(status).upper(), badge_font, navy_fill, center_wrap)
    for r in range(1, 4):
        _set_height(ws, r, 18)

    cod = informe.codigo_formato or 'F-141-IN'
    _merge_and_write(ws, 4, 4, N,
                     f'Código: {cod}  |  Emisión: 27/08/2009  |  Mod: 00  |  Versión: 1',
                     subtitle_font, white_fill, center_wrap)
    _set_height(ws, 4, 15)
    spacer(5)
    row = 6

    # ── Info table (same fields/order as PDF) ────────────────────────────────
    proyecto_nombre = informe.proyecto.nombre if informe.proyecto else '—'
    cliente_nombre = (informe.proyecto.cliente.nombre
                      if informe.proyecto and informe.proyecto.cliente else '—')
    fecha_str = informe.fecha.strftime('%d/%m/%Y') if informe.fecha else '—'
    dia_semana = informe.dia_semana or '—'
    topografia = 'Sí' if informe.comision_topografia else 'No'

    _fill_range(ws, row, 1, 2, label_font, pale_fill, left_wrap, cell_border)
    _merge_and_write(ws, row, 1, 2, 'OBRA', label_font, pale_fill, left_wrap, cell_border)
    _fill_range(ws, row, 3, N, value_font, white_fill, left_wrap, cell_border)
    _merge_and_write(ws, row, 3, N, proyecto_nombre, value_font, white_fill, left_wrap, cell_border)
    _set_height(ws, row, 22)
    row += 1

    for values in (
        ['CLIENTE', cliente_nombre, 'FECHA', fecha_str],
        ['DÍA', dia_semana, 'COMISIÓN TOPOGRAFÍA', topografia],
    ):
        group(row, info_groups, values,
              fonts=[label_font, value_font, label_font, value_font],
              fills=[pale_fill, white_fill, pale_fill, white_fill],
              aligns=[left_wrap, left_wrap, center_wrap, center_wrap],
              heights=[22])
        row += 1
    spacer(row)
    row += 1

    # ── Rain report ──────────────────────────────────────────────────────────
    subhead(row, 'REPORTE DE LLUVIA')
    row += 1

    horas_lluvia = {r.hora: r.con_lluvia for r in informe.reportes_lluvia.all()}
    hour_font = Font(bold=True, size=8, color='475569', name='Calibri')
    _fill_range(ws, row, 1, 2, hour_font, pale_fill, center_wrap, cell_border)
    _merge_and_write(ws, row, 1, 2, 'Hora', hour_font, pale_fill, center_wrap, cell_border)
    for h in range(24):
        _write_cell(ws, row, h + 3, h, hour_font, pale_fill, center_wrap, cell_border)
    _set_height(ws, row, 17)
    row += 1

    _fill_range(ws, row, 1, 2, hour_font, pale_fill, center_wrap, cell_border)
    _merge_and_write(ws, row, 1, 2, 'Lluvia', hour_font, pale_fill, center_wrap, cell_border)
    for h in range(24):
        has_rain = bool(horas_lluvia.get(h))
        _write_cell(ws, row, h + 3,
                    '///' if has_rain else '---',
                    Font(bold=True, size=8, color=WHITE if has_rain else '94A3B8', name='Calibri'),
                    rain_fill if has_rain else light_fill, center_wrap, cell_border)
    _set_height(ws, row, 17)
    row += 1

    rain_count = sum(1 for h in range(24) if horas_lluvia.get(h))
    _merge_and_write(ws, row, 1, N, f'Horas con lluvia: {rain_count} de 24',
                     subtitle_font, white_fill, left_wrap)
    _set_height(ws, row, 15)
    spacer(row)
    row += 1

    # ── Terrain status ───────────────────────────────────────────────────────
    inicio = informe.estado_terreno_inicio or '—'
    final = informe.estado_terreno_final or '—'
    group(row, info_groups,
          ['ESTADO TERRENO INICIO', inicio, 'ESTADO TERRENO FINAL', final],
          fonts=[label_font, body_font, label_font, body_font],
          aligns=[top_wrap, top_wrap, top_wrap, top_wrap],
          heights=[_est_height(inicio, 50), _est_height(final, 50)])
    row += 1
    spacer(row)
    row += 1

    # ── Resources: maquinaria / personal ─────────────────────────────────────
    detalles = list(informe.detalles.select_related('recurso__categoria'))
    maquinaria = [d for d in detalles
                  if not d.recurso.categoria.nombre.upper().startswith('PERSONAL')]
    personal = [d for d in detalles
                if d.recurso.categoria.nombre.upper().startswith('PERSONAL')]
    maquinaria += list(informe.maquinaria_libre.all().order_by('orden'))
    personal += list(informe.personal_libre.all().order_by('orden'))

    def resource_rows(items):
        result = []
        for item in items:
            nombre = item.recurso.nombre if hasattr(item, 'recurso') else (item.descripcion or '—')
            cantidad = float(item.cantidad) if item.cantidad else 0
            result.append((nombre, cantidad,
                           getattr(item, 'empresa', '') or '—',
                           getattr(item, 'notas', '') or '—'))
        return result

    def resource_table(ws_row, title, headers, items, empty_text, total_label):
        section_bar(ws_row, title)
        ws_row += 1
        for i, (c1, c2) in enumerate(resource_groups):
            _fill_range(ws, ws_row, c1, c2, section_font, navy_fill,
                        center_mid if i == 1 else left_wrap, cell_border)
            _merge_and_write(ws, ws_row, c1, c2, headers[i], section_font, navy_fill,
                             center_mid if i == 1 else left_wrap, cell_border)
        ws_row += 1

        total = 0
        if not items:
            _fill_range(ws, ws_row, 1, N, muted_font, white_fill, center_wrap, cell_border)
            _merge_and_write(ws, ws_row, 1, N, empty_text, muted_font, white_fill,
                             center_wrap, cell_border)
            _set_height(ws, ws_row, 19)
            ws_row += 1
        for i, values in enumerate(items):
            fill = light_fill if i % 2 else white_fill
            group(ws_row, resource_groups, values,
                  fonts=[body_font, body_bold, body_font, muted_font],
                  fills=[fill] * 4,
                  aligns=[top_wrap, center_mid, top_wrap, top_wrap],
                  heights=[_est_height(values[0], resource_chars[0]),
                           _est_height(values[3], resource_chars[3])])
            total += values[1]
            ws_row += 1

        _fill_range(ws, ws_row, 1, 18, total_font, light_blue_fill, left_wrap, cell_border)
        _merge_and_write(ws, ws_row, 1, 18, total_label, total_font,
                         light_blue_fill, left_wrap, cell_border)
        _fill_range(ws, ws_row, 19, N, total_font, light_blue_fill, center_mid, cell_border)
        _merge_and_write(ws, ws_row, 19, N, total,
                         Font(bold=True, size=11, color=NAVY, name='Calibri'),
                         light_blue_fill, center_mid, cell_border)
        _set_height(ws, ws_row, 20)
        return ws_row + 2

    row = resource_table(
        row,
        'MAQUINARIA — EQUIPOS — HERRAMIENTAS DE PODER Y VEHÍCULOS',
        ['DESCRIPCIÓN', 'CANT.', 'EMPRESA', 'NOTAS'],
        resource_rows(maquinaria), 'Sin maquinaria registrada', 'TOTAL MAQUINARIA',
    )
    row = resource_table(
        row,
        'PERSONAL DE OBRA',
        ['CARGO / DESCRIPCIÓN', 'CANT.', 'EMPRESA', 'NOTAS'],
        resource_rows(personal), 'Sin personal registrado', 'TOTAL PERSONAL',
    )

    # ── Activities ───────────────────────────────────────────────────────────
    section_bar(row, 'ACTIVIDADES DEL DÍA')
    row += 1

    cats = {}
    for act in informe.actividades.select_related('categoria').order_by('categoria__orden', 'orden'):
        cats.setdefault(act.categoria.nombre, []).append(act.descripcion)

    if not cats:
        _fill_range(ws, row, 1, N, muted_font, white_fill, center_wrap, cell_border)
        _merge_and_write(ws, row, 1, N, 'Sin actividades registradas',
                         muted_font, white_fill, center_wrap, cell_border)
        row += 1
    else:
        cat_font = Font(bold=True, size=9, color='475569', name='Calibri')
        cat_border = Border(left=Side(style='medium', color=NAVY),
                            right=thin, top=thin, bottom=thin)
        for cat_nombre, items in cats.items():
            _fill_range(ws, row, 1, N, cat_font, pale_fill, left_wrap, cat_border)
            _merge_and_write(ws, row, 1, N, cat_nombre, cat_font, pale_fill,
                             left_wrap, cat_border)
            _set_height(ws, row, 18)
            row += 1
            for idx, item in enumerate(items, 1):
                text = f'• {item}'
                _fill_range(ws, row, 1, N, body_font, white_fill, top_wrap, cell_border)
                _merge_and_write(ws, row, 1, N, text, body_font, white_fill,
                                 top_wrap, cell_border)
                _set_height(ws, row, _est_height(text, 135))
                row += 1
    spacer(row)
    row += 1

    # ── Observaciones ────────────────────────────────────────────────────────
    subhead(row, 'OBSERVACIONES GENERALES')
    row += 1
    obs = informe.observaciones_generales or 'Sin observaciones'
    obs_border = Border(left=Side(style='thin', color=NAVY),
                        right=thin, top=thin, bottom=thin)
    _fill_range(ws, row, 1, N, body_font, light_fill, top_wrap, cell_border)
    _merge_and_write(ws, row, 1, N, obs, body_font, light_fill, top_wrap, obs_border)
    _set_height(ws, row, _est_height(obs, 135, base=30))
    row += 2

    # ── Ítems de obra (mismo estilo de tabla que el PDF) ─────────────────────
    items_obra = list(informe.items_obra.all().order_by('orden'))
    if items_obra:
        section_bar(row, 'ÍTEMS DE OBRA')
        row += 1
        item_groups = [(1, 2), (3, 12), (13, 18), (19, N)]
        for i, (c1, c2) in enumerate(item_groups):
            _fill_range(ws, row, c1, c2, section_font, navy_fill,
                        center_mid if i in (0, 3) else left_wrap, cell_border)
            _merge_and_write(ws, row, c1, c2,
                             ['ÍTEM', 'DESCRIPCIÓN', 'EMPRESA', 'CANT.'][i],
                             section_font, navy_fill,
                             center_mid if i in (0, 3) else left_wrap, cell_border)
        row += 1
        for i, it in enumerate(items_obra):
            values = [it.item or '—', it.descripcion or '—', it.empresa or '—',
                      float(it.cantidad) if it.cantidad else 0]
            group(row, item_groups, values,
                  fonts=[body_bold, body_font, body_font, body_bold],
                  fills=[light_fill if i % 2 else white_fill] * 4,
                  aligns=[center_mid, top_wrap, top_wrap, center_mid],
                  heights=[_est_height(values[1], 52)])
            row += 1
        spacer(row)
        row += 1

    # ── Anexos fotográficos ──────────────────────────────────────────────────
    anexos = list(informe.anexos.all())
    if anexos:
        section_bar(row, 'ANEXOS FOTOGRÁFICOS')
        row += 1
        anexo_groups = [(1, 2), (3, 6), (7, 18), (19, N)]
        for i, (c1, c2) in enumerate(anexo_groups):
            _fill_range(ws, row, c1, c2, section_font, navy_fill,
                        center_mid if i == 0 else left_wrap, cell_border)
            _merge_and_write(ws, row, c1, c2,
                             ['N°', 'SECCIÓN', 'DESCRIPCIÓN', 'IMAGEN'][i],
                             section_font, navy_fill,
                             center_mid if i == 0 else left_wrap, cell_border)
        row += 1
        link_font = Font(size=9, color='0563C1', underline='single', name='Calibri')
        for i, anexo in enumerate(sorted(anexos, key=lambda a: (a.posicion or 0, a.orden or 0))):
            url = anexo.imagen.url if anexo.imagen else ''
            if url and url.startswith('/'):
                url = f'https://{os.getenv("AWS_S3_CUSTOM_DOMAIN")}' + url if os.getenv('AWS_S3_CUSTOM_DOMAIN') else url
            values = [anexo.posicion or i + 1, anexo.get_seccion_display(),
                      anexo.descripcion or '—', 'Ver imagen' if url else '—']
            group(row, anexo_groups, values,
                  fonts=[body_bold, body_font, body_font, link_font],
                  fills=[light_fill if i % 2 else white_fill] * 4,
                  aligns=[center_mid, left_wrap, top_wrap, center_mid],
                  heights=[_est_height(values[2], 62)])
            if url and url.startswith('http'):
                ws.cell(row, 19).hyperlink = url
            row += 1
        spacer(row)
        row += 1

    # ── Firmas ───────────────────────────────────────────────────────────────
    for c in range(1, N + 1):
        _write_cell(ws, row, c, '', border=Border(top=Side(style='medium', color=NAVY)))
    spacer(row, 5)
    row += 1

    def person(relation, text_fallback):
        employee = getattr(informe, relation, None)
        if not employee:
            return text_fallback or '____________________', '', employee
        try:
            name = f"{employee.primer_nombre} {employee.primer_apellido}".strip()
            name = name or str(employee)
        except Exception:
            name = str(employee)
        cargo = ''
        if hasattr(employee, 'cargo') and employee.cargo:
            cargo = getattr(employee.cargo, 'nombre', None) or str(employee.cargo)
        return name or '____________________', cargo or '', employee

    firmas = [
        ('PROFESIONAL No 1', *person('profesional_1', ''), 'profesional_1'),
        ('PROFESIONAL No 2', *person('profesional_2', ''), 'profesional_2'),
        ('ELABORADO POR', *person('elaborado_por', informe.elaborado_por_texto or ''), 'elaborado_por'),
        ('REVISADO POR', *person('revisado_por', informe.revisado_por_texto or ''), 'revisado_por'),
        ('APROBADO POR', '____________________', '', None, 'aprobado_por'),
    ]
    signature_groups = [(1, 5), (6, 10), (11, 15), (16, 20), (21, N)]

    for values, font, fill, height in (
        ([f[0] for f in firmas], signature_label, pale_fill, 18),
        (None, None, white_fill, 42),
        ([f[1] for f in firmas], signature_name, white_fill, 16),
        ([f[2] for f in firmas], signature_cargo, white_fill, 16),
    ):
        for i, (c1, c2) in enumerate(signature_groups):
            _fill_range(ws, row, c1, c2, font, fill, center_wrap, cell_border)
            _merge_and_write(ws, row, c1, c2, values[i] if values else '',
                             font, fill, center_wrap, cell_border)
            if values is None:
                image = _firma_image(_firma_bytes(firmas[i][3], firmas[i][4]))
                if image:
                    ws.add_image(image, f'{get_column_letter(c1)}{row}')
        _set_height(ws, row, height)
        row += 1

    # ── Print settings ───────────────────────────────────────────────────────
    ws.print_area = f'A1:{get_column_letter(N)}{row - 1}'
    ws.print_title_rows = '1:4'
    ws.page_setup.orientation = 'landscape'
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_margins.left = 0.25
    ws.page_margins.right = 0.25
    ws.page_margins.top = 0.4
    ws.page_margins.bottom = 0.4
    ws.print_options.horizontalCentered = True
    ws.freeze_panes = 'A6'

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


# --------------------------------------------------------------------------
# PDF export
# --------------------------------------------------------------------------

def generar_pdf(informe) -> bytes:
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4),
                            leftMargin=1 * cm, rightMargin=1 * cm,
                            topMargin=1 * cm, bottomMargin=1 * cm)
    styles = getSampleStyleSheet()
    HEADER_BG = colors.HexColor('#1e3a8a')
    h1 = ParagraphStyle('h1', parent=styles['Heading1'], fontSize=12,
                        alignment=1, spaceAfter=4)
    h2 = ParagraphStyle('h2', parent=styles['Heading3'], fontSize=9,
                        backColor=HEADER_BG, textColor=colors.white, leading=11,
                        spaceBefore=4, spaceAfter=2)
    body = ParagraphStyle('body', parent=styles['BodyText'], fontSize=8,
                          leading=10)

    flow = []

    logo_path = os.path.join(os.path.dirname(__file__), 'static', 'informe_diario', 'logo.png')
    if os.path.isfile(logo_path):
        logo_img = Image(logo_path, width=3.5*cm, height=1.5*cm)
        header_table = Table([[logo_img, Paragraph('CONSTRUCCIÓN DE OBRA – LIBRO DIARIO DE OBRA / INTERVENTORÍA', h1)]],
                             colWidths=[4*cm, 20*cm])
        header_table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        flow.append(header_table)
    else:
        flow.append(Paragraph('CONSTRUCCIÓN DE OBRA – LIBRO DIARIO DE OBRA / INTERVENTORÍA', h1))

    info = [
        ['OBRA:', (informe.proyecto.nombre if informe.proyecto else '—'), 'FECHA:', (informe.fecha.strftime('%d/%m/%Y') if informe.fecha else '—'),
         'DÍA:', informe.dia_semana or '—'],
    ]
    t = Table(info, colWidths=[2 * cm, 10 * cm, 2 * cm, 3 * cm, 1.5 * cm, 3 * cm])
    t.setStyle(TableStyle([
        ('FONT', (0, 0), (-1, -1), 'Helvetica', 8),
        ('FONT', (0, 0), (0, 0), 'Helvetica-Bold', 8),
        ('FONT', (2, 0), (2, 0), 'Helvetica-Bold', 8),
        ('FONT', (4, 0), (4, 0), 'Helvetica-Bold', 8),
        ('GRID', (0, 0), (-1, -1), 0.4, colors.grey),
    ]))
    flow.append(t)
    flow.append(Spacer(1, 6))

    flow.append(Paragraph('REPORTE DE LLUVIA (horas con lluvia)', h2))
    horas_lluvia = {r.hora: r.con_lluvia for r in informe.reportes_lluvia.all()}
    fila_h = ['Hora'] + [str(h) for h in range(24)]
    fila_v = ['Lluvia'] + ['X' if horas_lluvia.get(h) else '' for h in range(24)]
    t = Table([fila_h, fila_v], colWidths=[1.6 * cm] + [0.95 * cm] * 24)
    t.setStyle(TableStyle([
        ('FONT', (0, 0), (-1, -1), 'Helvetica', 7),
        ('FONT', (0, 0), (-1, 0), 'Helvetica-Bold', 7),
        ('BACKGROUND', (0, 0), (-1, 0), HEADER_BG),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('GRID', (0, 0), (-1, -1), 0.3, colors.grey),
    ]))
    flow.append(t)
    flow.append(Spacer(1, 6))

    detalles = list(informe.detalles.select_related('recurso__categoria'))
    maquinaria = [d for d in detalles if not d.recurso.categoria.nombre.upper().startswith('PERSONAL')]
    personal = [d for d in detalles if d.recurso.categoria.nombre.upper().startswith('PERSONAL')]

    maquinaria += list(informe.maquinaria_libre.all().order_by('orden'))
    personal += list(informe.personal_libre.all().order_by('orden'))

    max_rows = max(len(maquinaria), len(personal), 1)
    data = [['MAQUINARIA - EQUIPOS - HERRAMIENTAS - VEHÍCULOS', 'CANT.',
             'PERSONAL DE OBRA', 'CANT.']]
    for i in range(max_rows):
        if i < len(maquinaria):
            item = maquinaria[i]
            l_name = item.recurso.nombre if hasattr(item, 'recurso') else item.descripcion
            l_qty = str(item.cantidad)
        else:
            l_name = l_qty = ''
        if i < len(personal):
            item = personal[i]
            r_name = item.recurso.nombre if hasattr(item, 'recurso') else item.descripcion
            r_qty = str(item.cantidad)
        else:
            r_name = r_qty = ''
        data.append([l_name, l_qty, r_name, r_qty])

    data.append(['TOTAL',
                 str(sum(float(getattr(d, 'cantidad', 0)) for d in maquinaria)),
                 'Total Personal',
                 str(sum(float(getattr(d, 'cantidad', 0)) for d in personal))])
    t = Table(data, colWidths=[10 * cm, 2 * cm, 10 * cm, 2 * cm], repeatRows=1)
    t.setStyle(TableStyle([
        ('FONT', (0, 0), (-1, -1), 'Helvetica', 7),
        ('FONT', (0, 0), (-1, 0), 'Helvetica-Bold', 7),
        ('FONT', (0, -1), (-1, -1), 'Helvetica-Bold', 7),
        ('BACKGROUND', (0, 0), (-1, 0), HEADER_BG),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('BACKGROUND', (0, -1), (-1, -1), HEADER_BG),
        ('TEXTCOLOR', (0, -1), (-1, -1), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.3, colors.grey),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    flow.append(t)
    flow.append(Spacer(1, 6))

    flow.append(Paragraph('OBSERVACIONES GENERALES', h2))
    flow.append(Paragraph((informe.observaciones_generales or '—').replace('\n', '<br/>'), body))
    flow.append(Spacer(1, 4))

    t = Table([
        ['ESTADO DEL TERRENO AL INICIO', 'ESTADO DEL TERRENO AL FINAL'],
        [Paragraph((informe.estado_terreno_inicio or '—').replace('\n', '<br/>'), body),
         Paragraph((informe.estado_terreno_final or '—').replace('\n', '<br/>'), body)],
    ], colWidths=[12 * cm, 12 * cm])
    t.setStyle(TableStyle([
        ('FONT', (0, 0), (-1, 0), 'Helvetica-Bold', 8),
        ('BACKGROUND', (0, 0), (-1, 0), HEADER_BG),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.3, colors.grey),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    flow.append(t)
    flow.append(Spacer(1, 6))

    cats = {}
    for act in informe.actividades.select_related('categoria').order_by('categoria__orden', 'orden'):
        cats.setdefault(act.categoria.nombre, []).append(act.descripcion)
    for cat_nombre, items in cats.items():
        flow.append(Paragraph(cat_nombre, h2))
        for idx, item in enumerate(items, 1):
            flow.append(Paragraph(f"{idx}. {item}".replace('\n', '<br/>'), body))
        flow.append(Spacer(1, 4))

    items_obra = list(informe.items_obra.all().order_by('orden'))
    if items_obra:
        flow.append(Paragraph('ÍTEMS DE OBRA', h2))
        data_items = [['Item', 'Descripción', 'Empresa', 'Cantidad']]
        for it in items_obra:
            data_items.append([
                Paragraph(it.item, body),
                Paragraph(it.descripcion.replace('\n', '<br/>'), body),
                Paragraph(it.empresa, body),
                Paragraph(str(float(it.cantidad)), body)
            ])
        t_items = Table(data_items, colWidths=[2 * cm, 12 * cm, 6 * cm, 4 * cm])
        t_items.setStyle(TableStyle([
            ('FONT', (0, 0), (-1, -1), 'Helvetica', 7),
            ('FONT', (0, 0), (-1, 0), 'Helvetica-Bold', 7),
            ('BACKGROUND', (0, 0), (-1, 0), HEADER_BG),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.3, colors.grey),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        flow.append(t_items)
        flow.append(Spacer(1, 6))

    anexos = list(informe.anexos.all())
    if anexos:
        flow.append(PageBreak())
        flow.append(Paragraph('ANEXOS FOTOGRÁFICOS', h1))
        for a in anexos:
            try:
                img_path = a.imagen.url if a.imagen else None
                if img_path and img_path.startswith('http'):
                    flow.append(Paragraph(f"<b>Sección:</b> {a.get_seccion_display()}", body))
                    flow.append(Paragraph(f"<b>Descripción:</b> {a.descripcion}", body))
                    flow.append(Paragraph(f'<link href="{img_path}">{img_path}</link>', body))
                else:
                    flow.append(Paragraph(f"<b>{a.get_seccion_display()}:</b> {a.descripcion}", body))
                flow.append(Spacer(1, 4))
            except Exception:
                continue

    doc.build(flow)
    return buf.getvalue()
