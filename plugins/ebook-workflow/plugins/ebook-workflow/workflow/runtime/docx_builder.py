"""Editable document elements. Visual correctness still requires rendering."""
from pathlib import Path
from urllib.parse import urlparse
from .validation import require
from .bibliography import collect,markers,consumed_links,BIBLIOGRAPHY_TITLE

DOCUMENT_FONT='Pretendard'

def build_docx(manuscript,destination,project_root=None):
    from docx import Document
    from docx.shared import Pt,Inches
    from docx.enum.style import WD_STYLE_TYPE
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.opc.part import Part
    from docx.opc.packuri import PackURI
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    from lxml import etree
    doc=Document(); normal=doc.styles['Normal'];normal.font.size=Pt(11)
    if 'Footnote Reference' not in doc.styles:
        style=doc.styles.add_style('Footnote Reference',WD_STYLE_TYPE.CHARACTER)
        style.font.superscript=True
    if 'Footnote Text' not in doc.styles:
        style=doc.styles.add_style('Footnote Text',WD_STYLE_TYPE.PARAGRAPH)
        style.base_style=normal;style.font.size=Pt(10)
    for level in range(1,4):
        name=f'TOC {level}'
        if name not in doc.styles:
            doc.styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH).base_style=normal
    for style in doc.styles: style.element.get_or_add_rPr().get_or_add_rFonts()
    for element in doc.styles.element.xpath('.//w:rFonts'):
        for attribute in list(element.attrib):
            if 'theme' in attribute.lower(): del element.attrib[attribute]
        for script in ('ascii','hAnsi','eastAsia','cs'): element.set(qn('w:'+script),DOCUMENT_FONT)
    if manuscript.get('include_toc',True):
        doc.add_paragraph('목차',style='TOC Heading')
        field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'TOC \\o "1-3" \\h \\z \\u')
        doc.add_paragraph()._p.append(field)
    notes=OxmlElement('w:footnotes'); note_id=0
    for identifier,kind in [(-1,'separator'),(0,'continuationSeparator')]:
        foot=OxmlElement('w:footnote');foot.set(qn('w:id'),str(identifier));foot.set(qn('w:type'),kind)
        p=OxmlElement('w:p');r=OxmlElement('w:r');r.append(OxmlElement('w:'+kind));p.append(r);foot.append(p);notes.append(foot)
    def hyperlink(paragraph,text,url):
        require(urlparse(url).scheme in ('https','http'),'unsupported link protocol')
        relationship=doc.part.relate_to(url,RT.HYPERLINK,is_external=True)
        element=OxmlElement('w:hyperlink');element.set(qn('r:id'),relationship)
        run=OxmlElement('w:r');node=OxmlElement('w:t');node.text=text;run.append(node);element.append(run);paragraph._p.append(element)
    entries=collect(manuscript['blocks'])
    for block in manuscript['blocks']:
        paragraph=doc.add_heading(block['text'],level=min(3,int(block['heading_level']))) if block.get('heading_level') else doc.add_paragraph(block['text'])
        skipped=consumed_links(block,entries)
        for link in block.get('links',[]):
            if link['url'] not in skipped:hyperlink(paragraph,link['text'],link['url'])
        for text in block.get('footnotes',[]):
            note_id+=1
            ref=OxmlElement('w:footnoteReference');ref.set(qn('w:id'),str(note_id));paragraph.add_run(style='Footnote Reference')._r.append(ref)
            foot=OxmlElement('w:footnote');foot.set(qn('w:id'),str(note_id))
            p=OxmlElement('w:p');ppr=OxmlElement('w:pPr');pstyle=OxmlElement('w:pStyle');pstyle.set(qn('w:val'),'FootnoteText');ppr.append(pstyle);p.append(ppr)
            number=OxmlElement('w:r');rpr=OxmlElement('w:rPr');rstyle=OxmlElement('w:rStyle');rstyle.set(qn('w:val'),'FootnoteReference');rpr.append(rstyle);number.append(rpr);number.append(OxmlElement('w:footnoteRef'));p.append(number)
            r=OxmlElement('w:r');t=OxmlElement('w:t');t.set(qn('xml:space'),'preserve');t.text=' '+str(text);r.append(t);p.append(r);foot.append(p);notes.append(foot)
        for number in markers(block,entries):paragraph.add_run(f'[{number}]').font.superscript=True
        if block.get('table') is not None:
            rows=block['table']
            require(isinstance(rows,list) and rows and all(isinstance(row,list) and len(row)==len(rows[0]) and len(row)>0 for row in rows),'ragged or empty table')
            table=doc.add_table(rows=0,cols=len(rows[0]));table.style='Table Grid'
            for row in rows:
                cells=table.add_row().cells
                for index,value in enumerate(row): cells[index].text=str(value)
            table.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
        if block.get('image'):
            image=block['image'];require(project_root is not None,'image production root required')
            from .storage import safe_path
            path=safe_path(Path(project_root).resolve(),image['relative_path'])
            require(image.get('alt') and image.get('source'),'image description and source required')
            paragraph.paragraph_format.keep_with_next=True
            shape=doc.add_picture(str(path),width=Inches(5.5));shape._inline.docPr.set('descr',image['alt'])
            doc.paragraphs[-1].paragraph_format.keep_with_next=True
            doc.add_paragraph(image['alt']+' — '+image['source'])
    if entries:
        heading=doc.add_heading(BIBLIOGRAPHY_TITLE,level=1);heading.paragraph_format.page_break_before=True
        for entry in entries:
            paragraph=doc.add_paragraph(f"{entry['number']}. {entry['text']}")
            if entry['url']:paragraph.add_run(' — ');hyperlink(paragraph,entry['url'],entry['url'])
    if note_id:
        part=Part(PackURI('/word/footnotes.xml'),'application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml',etree.tostring(notes,xml_declaration=True,encoding='UTF-8',standalone=True),doc.part.package)
        doc.part.relate_to(part,RT.FOOTNOTES)
    destination=Path(destination);destination.parent.mkdir(parents=True,exist_ok=True);doc.save(destination)
    return destination
