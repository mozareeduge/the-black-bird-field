from __future__ import annotations
import argparse, hashlib, json, os, shutil
from pathlib import Path
from html import escape
from content import load_site, load_works, load_research, load_writing, load_protected_artifacts
from flight import field, ink, pages, reading, work

ROOT=Path(__file__).resolve().parents[1]
PUBLIC=ROOT/'public'
# Tests and parallel agents build into their own folder: TBBF_DIST=<dir>. Default is dist/ in the repository.
DIST=Path(os.environ['TBBF_DIST']) if os.environ.get('TBBF_DIST') else ROOT/'dist'
LEGACY={
 'works.html':'works/index.html','black-bird.html':'works/the-black-bird/index.html','winter-road.html':'works/winter-road/index.html',
 'unhappy-scenario.html':'works/unhappy-scenario/index.html','grave-machine.html':'works/grave-machine/index.html','taroke-remixer.html':'works/taroko-remixer/index.html',
 'works/taroke-remixer/index.html':'works/taroko-remixer/index.html',
 'practice.html':'practice/index.html','about.html':'about/index.html','contact.html':'contact/index.html',
}
# Section roots that have a single title for now: /writing/ and /research/ forward to it (GitHub Pages cannot send a 301).
SECTION_REDIRECTS={
 'writing/index.html':'writing/ten-research-poems/index.html',
 'research/index.html':'research/taroko-gorge-ecosystem/index.html',
}

def sha256(path:Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def git_blob_sha1(path:Path) -> str:
    data=path.read_bytes()
    return hashlib.sha1(b'blob '+str(len(data)).encode('ascii')+b'\0'+data).hexdigest()

def write(rel,text):
    p=DIST/rel; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(text,encoding='utf-8')

def write_preview_drawings(works):
    """public/admin/drawings.json: the ink drawings for the editor preview (preview-render.js cannot run Python)."""
    text=json.dumps({w['slug']:ink.drawing_html(w['slug']) for w in works if ink.has_drawing(w['slug'])},ensure_ascii=False,indent=0)+'\n'
    p=PUBLIC/'admin'/'drawings.json'
    if not p.is_file() or p.read_text(encoding='utf-8')!=text: p.write_text(text,encoding='utf-8',newline='\n')

def legacy_stub(old,target,origin):
    return pages.redirect_stub(old,target,origin)

def bundle(folder:str,suffix:str,joiner:str) -> str:
    """Concatenate public/<folder>/NN-name.<suffix> in filename order (the NN prefix is the cascade/load order)."""
    parts=[]
    for p in sorted((PUBLIC/folder).glob('*.'+suffix)):
        parts.append(f'/* {p.name} */\n'+p.read_text(encoding='utf-8').strip()+'\n')
    return joiner.join(parts)

def protected_paths(authority:dict):
    a=authority['artifacts']
    grave=a['grave_machine_runtime']; cv=a['academic_cv']
    return (ROOT/grave['source_path'], grave, ROOT/cv['source_path'], cv)

def validate_sources(site,works,authority,strict_protected=True):
    errors=[]
    def walk(value, where):
        if isinstance(value, dict):
            for k,v in value.items(): walk(v, f'{where}.{k}')
        elif isinstance(value, list):
            for i,v in enumerate(value): walk(v, f'{where}[{i}]')
        elif isinstance(value, str) and 'TODO' in value:
            errors.append(f'unresolved TODO: {where}')
    walk(site,'site')
    for w in works:
        walk(w, w['slug'])
        roles=['poster',w['feature_image']]+[x['role'] for x in w['views']['items']]
        for role in set(roles):
            for size in ('desktop','mobile'):
                p=PUBLIC/'assets'/w['asset_slug']/f'{role}-{size}.webp'
                if not p.is_file(): errors.append(f'missing asset: {p.relative_to(ROOT)}')
        motion=w.get('motion') or {}
        if motion.get('enabled'):
            for key in ('desktop_file','mobile_file'):
                mp=PUBLIC/'assets'/w['asset_slug']/motion[key]
                if not mp.is_file(): errors.append(f'missing motion asset: {mp.relative_to(ROOT)}')
                elif mp.stat().st_size>1_500_000: errors.append(f'motion asset exceeds 1.5 MB budget: {mp.relative_to(ROOT)}')
    grave_path,grave,cv_path,cv=protected_paths(authority)
    if strict_protected:
        if not grave_path.is_file():
            errors.append(f"missing protected Grave-Machine runtime: {grave['source_path']}")
        else:
            if grave_path.stat().st_size!=grave['size_bytes']: errors.append(f"protected Grave-Machine runtime size mismatch: {grave_path.stat().st_size}")
            actual=sha256(grave_path)
            if actual!=grave['sha256']: errors.append(f'protected Grave-Machine runtime checksum mismatch: {actual}')
            blob=git_blob_sha1(grave_path)
            if blob!=grave['git_blob_sha1']: errors.append(f'protected Grave-Machine git-blob checksum mismatch: {blob}')
        if not cv_path.is_file():
            errors.append(f"missing protected CV: {cv['source_path']}")
        else:
            with cv_path.open('rb') as cv_file:
                if cv_file.read(5)!=b'%PDF-':
                    errors.append('protected CV is not a PDF')
            if cv_path.stat().st_size!=cv['size_bytes']:
                errors.append(f"protected CV size mismatch: {cv_path.stat().st_size}")
            actual=git_blob_sha1(cv_path)
            if actual!=cv['git_blob_sha1']:
                errors.append(f'protected CV git-blob checksum mismatch: {actual}')
    if errors: raise SystemExit('SOURCE VALIDATION FAILED\n- '+'\n- '.join(errors))

def build(strict_protected=True):
    site=load_site(); works=load_works(); research=load_research(); writing=load_writing(); authority=load_protected_artifacts()
    validate_sources(site,works,authority,strict_protected)
    write_preview_drawings(works)
    if DIST.exists(): shutil.rmtree(DIST)
    DIST.mkdir(parents=True)
    # One stylesheet and one script, concatenated from public/css/NN-*.css and public/js/NN-*.js in filename order.
    (DIST/'site.css').write_text(bundle('css','css','\n'),encoding='utf-8')
    (DIST/'site.js').write_text(bundle('js','js','\n;\n'),encoding='utf-8')
    shutil.copytree(PUBLIC/'fonts',DIST/'fonts')
    shutil.copytree(PUBLIC/'favicon',DIST/'favicon')
    shutil.copytree(PUBLIC/'assets',DIST/'assets')
    shutil.copytree(PUBLIC/'admin',DIST/'admin')
    # Published content for the editor preview (public/admin/preview.js) to draw pages the editor has not opened.
    (DIST/'admin'/'preview-data.json').write_text(json.dumps({'site':site,'works':works},ensure_ascii=False),encoding='utf8')
    (DIST/'.nojekyll').write_text('',encoding='utf8')
    (DIST/'CNAME').write_text(site['site_origin'].removeprefix('https://').removeprefix('http://')+'\n',encoding='utf8')
    grave_path,grave,cv_path,cv=protected_paths(authority)
    if cv_path.is_file():
        cvout=DIST/cv['output_path']; cvout.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(cv_path,cvout)
    if grave_path.is_file():
        out=DIST/grave['output_path']; out.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(grave_path,out)
        shutil.copytree(grave_path.parent/'favicon',out.parent/'favicon')
    # Pages: every renderer returns (output_path, html).
    for out,html in (field.render_home(site,works),field.render_works(site,works)): write(out,html)
    for w in works: write(*work.render_work(site,works,w))
    for render in (pages.render_practice,pages.render_about,pages.render_contact,pages.render_missing): write(*render(site,works))
    for r in research: write(*reading.render_research_page(site,works,r))
    # Writing editions: complete texts in their own language/direction; the edition PDF ships beside them.
    if writing: shutil.copytree(PUBLIC/'writing-assets',DIST/'writing-assets')
    for wp in writing:
        src=PUBLIC/wp['pdf']['path']
        if sha256(src)!=wp['pdf']['sha256']: raise SystemExit(f"SOURCE VALIDATION FAILED\n- {wp['pdf']['path']}: sha256 differs from content/writing/{wp['slug']}.json")
        out=DIST/wp['pdf']['path']; out.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(src,out)
        write(*reading.render_writing_page(site,works,wp))
    for old,target in {**LEGACY,**SECTION_REDIRECTS}.items(): write(old,legacy_stub(old,target,site['site_origin']))
    urls=['/','/works/']+[f"/works/{w['slug']}/" for w in works]+['/practice/','/about/','/contact/']+[f"/research/{r['slug']}/" for r in research]+[f"/writing/{wp['slug']}/" for wp in writing]
    xml='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'  <url><loc>{escape(site["site_origin"]+u)}</loc></url>\n' for u in urls)+'</urlset>\n'
    write('sitemap.xml',xml); write('robots.txt',f'User-agent: *\nAllow: /\nSitemap: {site["site_origin"]}/sitemap.xml\n')
    return site,works

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--package-preview',action='store_true',help='build portfolio shell before protected current-production binaries are inherited'); ap.add_argument('--check',action='store_true')
    a=ap.parse_args(); strict=not a.package_preview
    if a.check and not strict: raise SystemExit('--check cannot be combined with --package-preview')
    site,works=build(strict_protected=strict)
    print(f'Built {len(works)}-work portfolio -> {DIST}')
    if not strict: print('PACKAGE PREVIEW ONLY: protected Grave runtime and CV are intentionally inherited during migration into the current clone.')
if __name__=='__main__': main()
