# UN-branded province + canton profiles PDF (flood chronicity, EFCI) -- 24 provinces + 221 cantons
import pandas as pd, numpy as np, geopandas as gpd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.backends.backend_pdf import PdfPages
from PIL import Image
import glob
R='/sessions/brave-dreamy-fermat/mnt/ENSO_Flood_Chronicity_ECU/'
for f in glob.glob('/sessions/brave-dreamy-fermat/.fonts/Roboto-*.ttf'): fm.fontManager.addfont(f)
plt.rcParams.update({'font.family':'Roboto','font.size':8,'axes.spines.top':False,'axes.spines.right':False})
NAVY='#002E6E'; BLUE='#009EDB'; MID='#0074B7'; GREY='#4D5560'; PALE='#E3EDF6'
CLS={'Muy Baja':'#E3EDF6','Baja':'#A9D0EA','Moderada':'#64BDEA','Alta':'#0074B7','Muy Alta':'#002E6E'}
CLS_TXT={'Muy Baja':'black','Baja':'black','Moderada':'black','Alta':'white','Muy Alta':'white'}
emb=np.array(Image.open(R+'ONU/assets/un_emblem_blue.png').convert('RGBA'))
eu=np.array(Image.open(R+'ONU/assets/eu_funded_ha_es_1200.png').convert('RGBA'))
P=R+'data/processed/'
master=gpd.read_file(P+'mapa_master_canton.gpkg').drop(columns='geometry').sort_values('efci',ascending=False).reset_index(drop=True)
master['ranking_nacional']=range(1,len(master)+1)
prov=pd.read_csv(P+'efci_composite_provincia.csv'); prov=prov[prov['hazard_type']=='TODOS'].sort_values('efci',ascending=False).reset_index(drop=True)
prov['ranking_nacional']=range(1,len(prov)+1)
he=gpd.read_file(P+'hazard_event_geo.gpkg',layer='hazard_event')
cn=gpd.read_file(P+'adm2_canton.geojson')[['canton_code','canton_name_official']]
cn['canton_code']=cn['canton_code'].astype(str); he['canton_code']=he['canton_code'].astype(str)
ev_c=he.groupby(['canton_code','year']).size().rename('n').reset_index()
ev_p=he.groupby(['province_name_official','year']).size().rename('n').reset_index()
ANIOS=sorted(he['year'].unique().tolist())
SUB=[('severity_index','Severidad'),('recurrence_index','Recurrencia'),('persistence_index','Persistencia'),('enso_magnitude_mean','Magnitud ENSO')]
def frame(fig,page):
    # header logos + footer
    a=fig.add_axes([0.05,0.945,0.07,0.04]); a.imshow(emb); a.axis('off')
    b=fig.add_axes([0.70,0.945,0.25,0.04]); b.imshow(eu); b.axis('off')
    fig.add_artist(plt.Line2D([0.05,0.95],[0.935,0.935],color=BLUE,lw=1.4,transform=fig.transFigure))
    fig.add_artist(plt.Line2D([0.05,0.95],[0.045,0.045],color=BLUE,lw=0.6,transform=fig.transFigure))
    fig.text(0.05,0.028,'Elaborado por 3iS · © 2026 · Fuente: base histórica SNGRE/ECU911 2015–2025, metodología HCI',fontsize=6.5,color=GREY)
    fig.text(0.95,0.028,f'Página {page}',fontsize=6.5,color=GREY,ha='right')
def head(fig,t,sub,cls,val,rank):
    fig.text(0.05,0.885,t,fontsize=19,fontweight='bold',color=NAVY)
    fig.text(0.05,0.857,sub,fontsize=10,color=GREY)
    fig.patches.append(plt.Rectangle((0.72,0.845),0.23,0.075,transform=fig.transFigure,facecolor=CLS.get(cls,'#ccc'),edgecolor=NAVY,lw=0.6))
    c=CLS_TXT.get(cls,'black')
    fig.text(0.835,0.893,f'EFCI {val:.3f}',ha='center',fontsize=12,fontweight='bold',color=c)
    fig.text(0.835,0.862,cls,ha='center',fontsize=9,color=c)
    fig.text(0.05,0.825,rank,fontsize=9.5,color=MID,fontweight='bold')
def subidx(ax,fila):
    v=[fila[c] for c,_ in SUB]; l=[x for _,x in SUB]
    ax.barh(l,v,color=MID); ax.set_xlim(0,1.12); ax.invert_yaxis()
    ax.set_title('Subíndices EFCI (0–1)',fontsize=9.5,loc='left',color=NAVY,fontweight='bold')
    ax.tick_params(labelsize=8.5,colors=GREY); ax.spines['bottom'].set_visible(False); ax.set_xticks([])
    for i,x in enumerate(v): ax.text(x+0.02,i,f'{x:.3f}',va='center',fontsize=8,color='black')
def trend(ax,s):
    s=s.reindex(ANIOS,fill_value=0)
    ax.bar(s.index.astype(str),s.values,color=BLUE)
    ax.set_title('Eventos por año',fontsize=9.5,loc='left',color=NAVY,fontweight='bold')
    ax.tick_params(axis='x',rotation=90,labelsize=7,colors=GREY); ax.tick_params(axis='y',labelsize=7.5,colors=GREY)
    for i,x in enumerate(s.values):
        if x>0: ax.text(i,x,f'{int(x)}',ha='center',va='bottom',fontsize=6.5)
def table(ax,rows):
    ax.axis('off')
    t=ax.table(cellText=rows,colLabels=['Indicador','Valor'],loc='upper center',cellLoc='left',colWidths=[0.65,0.35])
    t.auto_set_font_size(False); t.set_fontsize(8.5); t.scale(1,1.7)
    for (r,c),cell in t.get_celld().items():
        cell.set_edgecolor('#C5DFEF')
        if r==0: cell.set_facecolor(NAVY); cell.set_text_props(color='white',fontweight='bold')
        elif r%2==0: cell.set_facecolor(PALE)
def page_prov(pdf,f,n):
    fig=plt.figure(figsize=(8.5,11)); frame(fig,n)
    head(fig,f['province_name_official'],'Perfil de provincia · Cronicidad de inundaciones por El Niño',f['clase_efci'],f['efci'],f"Ranking nacional (provincias): {f['ranking_nacional']} de 24")
    subidx(fig.add_axes([0.14,0.55,0.32,0.22]),f)
    s=ev_p[ev_p['province_name_official']==f['province_name_official']].set_index('year')['n']
    trend(fig.add_axes([0.56,0.55,0.39,0.22]),s)
    table(fig.add_axes([0.05,0.15,0.9,0.3]),[['Nº de eventos (2015–2025)',f"{int(f['n_eventos']):,}"],['Clase de cronicidad EFCI',f['clase_efci']],['Índice de severidad',f"{f['severity_index']:.3f}"],['Índice de recurrencia',f"{f['recurrence_index']:.3f}"],['Índice de persistencia',f"{f['persistence_index']:.3f}"],['Magnitud ENSO (media)',f"{f['enso_magnitude_mean']:.3f}"]])
    pdf.savefig(fig); plt.close(fig)
def page_cant(pdf,f,n):
    fig=plt.figure(figsize=(8.5,11)); frame(fig,n)
    head(fig,f['canton_name_official'],f"Perfil de cantón · Provincia de {f['province_name_official']}",f['clase_efci'],f['efci'],f"Ranking nacional (cantones): {f['ranking_nacional']} de 221")
    subidx(fig.add_axes([0.14,0.55,0.32,0.22]),f)
    s=ev_c[ev_c['canton_code']==f['canton_code']].set_index('year')['n']
    trend(fig.add_axes([0.56,0.55,0.39,0.22]),s)
    table(fig.add_axes([0.05,0.15,0.9,0.3]),[['Nº de eventos (2015–2025)',f"{int(f['frecuencia_inundaciones']):,}"],['Años afectados',f"{int(f['anios_afectados'])} de 11"],['Meses en El Niño con evento',f"{int(f['frecuencia_enso']):,}"],['Clasificación hotspot (Getis-Ord Gi*)',f['gi_clase_efci']],['Población afectada (máx. histórico)',f"{int(f['poblacion_total']):,}"],['Pérdidas agrícolas (máx. histórico, ha)',f"{f['agricultura_total']:,.1f}"],['Viviendas afectadas/destruidas (máx. histórico)',f"{int(f['vivienda_total']):,}"]])
    pdf.savefig(fig); plt.close(fig)
out=R+'ONU/documentos/Perfiles_EFCI_Ecuador_ONU.pdf'
with PdfPages(out,metadata={'Title':'Perfiles de cronicidad de inundaciones por El Niño (EFCI) - Ecuador','Author':'3iS'}) as pdf:
    fig=plt.figure(figsize=(8.5,11)); fig.patch.set_facecolor(BLUE)
    wem=emb.copy(); wem[...,:3]=255
    a=fig.add_axes([0.08,0.82,0.18,0.12]); a.imshow(wem); a.axis('off')
    fig.text(0.08,0.52,'Perfiles de cronicidad de\ninundaciones por El Niño',fontsize=30,fontweight='bold',color='white',va='bottom')
    fig.text(0.08,0.45,'24 provincias + 221 cantones · Ecuador 2015–2025 · EFCI',fontsize=13,color='white')
    fig.text(0.08,0.12,'En apoyo a la Oficina de la Coordinadora Residente de las Naciones Unidas en Ecuador\nElaborado por 3iS · © 2026',fontsize=10,color='white')
    al=eu[...,3:4]/255.0; euw=(eu[...,:3]*al+255*(1-al)).astype('uint8')
    pad=np.full((euw.shape[0]+60,euw.shape[1]+120,3),255,'uint8'); pad[30:-30,60:-60]=euw
    b=fig.add_axes([0.58,0.04,0.36,0.1]); b.imshow(pad); b.axis('off')
    pdf.savefig(fig); plt.close(fig)
    n=1
    for _,fp in prov.iterrows():
        n+=1; page_prov(pdf,fp,n)
        for _,fc in master[master['province_name_official']==fp['province_name_official']].sort_values('efci',ascending=False).iterrows():
            n+=1; page_cant(pdf,fc,n)
print('pages',n)
