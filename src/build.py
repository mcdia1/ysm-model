from model import *
from paint import build_texture,SIZE
from motion import motions
import zipfile
def export(k,bs):
    d=read(T/(k+'_rig.json'));g=d['minecraft:geometry'][0]
    g['bones']=bs;g['description'].update(identifier='geometry.chihaya_anon.'+k,texture_width=SIZE,texture_height=SIZE)
    save(PACK/('models/'+k+'.json'),d)
if __name__=='__main__':
    for subdir in ('textures','models','animations'):(PACK/subdir).mkdir(parents=True,exist_ok=True)
    (ROOT/'dist').mkdir(exist_ok=True)
    foundation();hair();tailoring();dress()
    build_texture()
    export('main',list(bones.values()));export('arm',first_person())
    index=dict(spec=2,metadata=dict(name='千早爱音 · MyGO!!!!! 演出服',tips='Chihaya Anon  /  非官方同人模型 · 个人使用'),
        properties=dict(height_scale=.7,width_scale=.7,default_texture='default',preview_animation='idle',merge_multiline_expr=True,
                        extra_animation={'extra'+str(i):'动作 '+str(i+1) for i in range(8)}),
        files=dict(player=dict(model=dict(main='models/main.json',arm='models/arm.json'),
                           animation=motions(),animation_controllers=[],texture=['textures/default.png'])))
    save(PACK/'ysm.json',index)
    save(ROOT/'src/parts.json',[{'bone':g,'material':m,'front':c['uv']['north']['uv']} for g,m,c in parts])
    with zipfile.ZipFile(ROOT/'dist'/f'{PACK.name}.zip','w') as zz:
        for p in sorted(PACK.rglob('*')):
            if p.is_file():zz.writestr(zipfile.ZipInfo(p.relative_to(PACK).as_posix()),p.read_bytes(),zipfile.ZIP_DEFLATED,9)
    print('Built',len(bones),'bones',len(parts),'cubes',len(first_person()),'FP groups')
