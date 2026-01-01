import pandas as pd
import networkx as nx
import math
import time
import numpy as np
import copy
import matplotlib.pyplot as plt
df = pd.read_csv(
    "nodes.csv",
    sep=";",
    decimal=","
)
df["id"] = df["id"].astype(int)
df["x"] = df["x"].astype(float)
df["y"] = df["y"].astype(float)

G = nx.Graph()
G.add_node(0, pos=(0.0, 0.0))
for _, row in df.iterrows():
    G.add_node(row["id"], pos=(row["x"], row["y"]))

nodes = list(G.nodes(data=True))

for i in range(len(nodes)):
    for j in range(i + 1, len(nodes)):
        u, data_u = nodes[i]
        v, data_v = nodes[j]

        x1, y1 = data_u["pos"]
        x2, y2 = data_v["pos"]

        dist = math.dist((x1, y1), (x2, y2))
        G.add_edge(u, v, weight=dist)


print("==============================================")
print("Teslimat Noktası Sayısı:", G.number_of_nodes()-1)
print("Noktalar Arası Toplam Yol Sayısı:", G.number_of_edges())

total_demand = df["demand"].sum()
print("Toplam Teslimat (Toplam Talep):", total_demand)
print("==============================================")

while True:
    try:
        arac_kapasitesi = int(input(" Bir aracın kapasitesini giriniz: "))
        

        if arac_kapasitesi <= 0:
            print("Araç kapasitesi pozitif bir sayı olmalıdır.")
            continue

        if arac_kapasitesi >= total_demand:
            print(
                "Hatalı giriş!\n"
                "   Tek aracın kapasitesi toplam talepten büyük veya eşit olamaz.\n"
                f"   Toplam talep: {total_demand}"
            )
            continue

        print("Araç kapasitesi kabul edildi.")
        break

    except ValueError:
        print("Lütfen geçerli bir tam sayı giriniz.")

print("==============================================")
gerekli_arac_sayisi = math.ceil(total_demand / arac_kapasitesi)


dugum_sayisi = G.number_of_nodes()
mesafe_matrisi = np.zeros((dugum_sayisi, dugum_sayisi))


for u, v, veri in G.edges(data=True):
    mesafe = veri['weight']
    # İndeksleri zorla tam sayı (int) yapıyoruz
    i, j = int(u), int(v)
    mesafe_matrisi[i][j] = mesafe
    mesafe_matrisi[j][i] = mesafe


talepler = {0: 0}  
for _, satir in df.iterrows():
    talepler[int(satir["id"])] = int(satir["demand"])



import random

def enerji_hesapla(siralama, talepler, kapasite, mesafe_matrisi, min_arac):
    toplam_mesafe = 0
    mevcut_yuk = 0
    mevcut_konum = 0 
    kullanilan_arac_sayisi = 1
    
    for nokta in siralama:
        if mevcut_yuk + talepler[nokta] <= kapasite:
            toplam_mesafe += mesafe_matrisi[mevcut_konum][nokta]
            mevcut_yuk += talepler[nokta]
            mevcut_konum = nokta
        else:
            # Yeni araca geçiş
            toplam_mesafe += mesafe_matrisi[mevcut_konum][0]
            toplam_mesafe += mesafe_matrisi[0][nokta]
            mevcut_yuk = talepler[nokta]
            mevcut_konum = nokta
            kullanilan_arac_sayisi += 1
            
    toplam_mesafe += mesafe_matrisi[mevcut_konum][0]
    
    # --- CEZA FONKSİYONU ---
    ceza_katsayisi = 500 
    fazla_arac = max(0, kullanilan_arac_sayisi - min_arac)
    ceza_puani = fazla_arac * ceza_katsayisi
    
    return toplam_mesafe + ceza_puani

def mutasyon_yap(siralama):
    yeni = siralama.copy()
    i, j = random.sample(range(len(yeni)), 2)
    yeni[i], yeni[j] = yeni[j], yeni[i]
    return yeni

populasyon_boyutu = 10
iterasyon = 30000
baslangic_ke = 2000
ayrisma_esigi = 100 
teslimat_idleri = [int(id) for id in talepler.keys() if id != 0]

molekuller = []

for _ in range(populasyon_boyutu):
    cozum = random.sample(teslimat_idleri, len(teslimat_idleri))
    pe = enerji_hesapla(cozum, talepler, arac_kapasitesi, mesafe_matrisi,gerekli_arac_sayisi)
    molekuller.append({'cozum': cozum, 'pe': pe, 'ke': baslangic_ke, 'vurus': 0})

en_iyi_molekul = copy.deepcopy(min(molekuller, key=lambda x: x['pe']))
gelisim_grafigi = []

print("\nCRO Optimizasyonu Başlatıldı...")
baslangic_zamani = time.time()

for i in range(iterasyon):
    
    secim = random.random()
    
    if secim > 0.5 or len(molekuller) < 2:
        # TEKLİ MOLEKÜL REAKSİYONLARI (Duvara Çarpma veya Ayrışma)
        idx = random.randint(0, len(molekuller) - 1)
        m = molekuller[idx]
        
        if m['vurus'] > ayrisma_esigi:
            # AYRIŞMA (DECOMPOSITION)
            c1 = random.sample(teslimat_idleri, len(teslimat_idleri))
            pe1 = enerji_hesapla(c1, talepler, arac_kapasitesi, mesafe_matrisi,gerekli_arac_sayisi)
            m['cozum'], m['pe'], m['ke'], m['vurus'] = c1, pe1, m['ke'] * 0.5, 0
        else:
            # DUVARA ÇARPMA (ON-WALL)
            yeni_c = mutasyon_yap(m['cozum'])
            yeni_pe = enerji_hesapla(yeni_c, talepler, arac_kapasitesi, mesafe_matrisi,gerekli_arac_sayisi)
            if yeni_pe <= m['pe'] + m['ke']:
                m['ke'] = (m['pe'] + m['ke'] - yeni_pe) * 0.8
                m['pe'], m['cozum'], m['vurus'] = yeni_pe, yeni_c, 0
            else:
                m['vurus'] += 1
    else:
        # ÇOKLU MOLEKÜL REAKSİYONLARI (Sentez veya Moleküller Arası Çarpma)
        idx1, idx2 = random.sample(range(len(molekuller)), 2)
        m1, m2 = molekuller[idx1], molekuller[idx2]
        
        if m1['ke'] < 10 and m2['ke'] < 10:
            # SENTEZ (SYNTHESIS)
            yeni_c = random.sample(teslimat_idleri, len(teslimat_idleri))
            yeni_pe = enerji_hesapla(yeni_c, talepler, arac_kapasitesi, mesafe_matrisi,gerekli_arac_sayisi)
            if m1['pe'] + m2['pe'] >= yeni_pe:
                m1['pe'], m1['cozum'], m1['ke'], m1['vurus'] = yeni_pe, yeni_c, m1['ke'] + m2['ke'], 0
                molekuller.pop(idx2)
        else:
            # MOLEKÜLLER ARASI ÇARPMA
            yeni_c1 = mutasyon_yap(m1['cozum'])
            yeni_pe1 = enerji_hesapla(yeni_c1, talepler, arac_kapasitesi, mesafe_matrisi,gerekli_arac_sayisi)
            if m1['pe'] + m1['ke'] >= yeni_pe1:
                m1['pe'], m1['cozum'], m1['vurus'] = yeni_pe1, yeni_c1, 0

    
    guncel_en_iyi = min(molekuller, key=lambda x: x['pe'])
    if guncel_en_iyi['pe'] < en_iyi_molekul['pe']:
        en_iyi_molekul = copy.deepcopy(guncel_en_iyi)
    gelisim_grafigi.append(en_iyi_molekul['pe'])

bitis_zamani = time.time()
gecen_sure = bitis_zamani - baslangic_zamani



def rota_detay(siralama, talepler, kapasite):
    r_listesi, gecici = [], [0]
    yuk = 0
    for n in siralama:
        if yuk + talepler[n] <= kapasite:
            gecici.append(n); yuk += talepler[n]
        else:
            gecici.append(0); r_listesi.append(gecici)
            gecici = [0, n]; yuk = talepler[n]
    gecici.append(0); r_listesi.append(gecici)
    return r_listesi

nihai_rotalar = rota_detay(en_iyi_molekul['cozum'], talepler, arac_kapasitesi)


print("\n" + "="*60)
print(f"{'ARAÇ BAZLI ROTA VE YÜK DETAYLARI':^60}")
print("="*60)

toplam_yol = 0
for i, rota in enumerate(nihai_rotalar, 1):
    r_mesafe = sum(mesafe_matrisi[rota[j]][rota[j+1]] for j in range(len(rota)-1))
    r_yuk = sum(talepler[n] for n in rota)
    toplam_yol += r_mesafe
    
    
    rota_isimlendirilmis = ["Depo" if durak == 0 else str(durak) for durak in rota]
    rota_str = " -> ".join(rota_isimlendirilmis)
    
    print(f"ARAÇ {i:02d} | Yük: {r_yuk:3d} | Mesafe: {r_mesafe:7.2f} km")
    print(f"Rota: {rota_str}")
    print("-" * 60)

print(f"GENEL TOPLAM MESAFE      : {toplam_yol:.2f} km")
print(f"KULLANILAN ARAÇ SAYISI   : {len(nihai_rotalar)}")
print(f"ÇALIŞMA SÜRESİ           : {gecen_sure:.2f} saniye")
print(f"MİNUMUM GEREKLİ ARAÇ (MATEMATİKSEL): {gerekli_arac_sayisi}")
print("="*60)



# YAKINSAMA EĞRİSİ
plt.figure(figsize=(10, 4))
plt.plot(gelisim_grafigi, color='green')
plt.title("CRO Yakınsama Eğrisi (Mesafe Optimizasyonu)")
plt.xlabel("İterasyon"); plt.ylabel("Toplam Mesafe (PE)")
plt.grid(True, linestyle=':', alpha=0.6)

# GÖRSEL HARİTA 
plt.figure(figsize=(14, 9)) # Genişliği biraz artırdık ki lejant sığsın
pos = {n: G.nodes[n]['pos'] for n in G.nodes}


cmap = plt.get_cmap('rainbow')
renk_listesi = [cmap(i) for i in np.linspace(0, 1, len(nihai_rotalar))]


for idx, rota in enumerate(nihai_rotalar):
    edge_list = [(rota[i], rota[i+1]) for i in range(len(rota)-1)]
    # Her araç için 'label' ekliyoruz ki lejantta görünsün
    nx.draw_networkx_edges(G, pos, edgelist=edge_list, 
                           edge_color=[renk_listesi[idx]], 
                           width=2, alpha=0.7, 
                           label=f"Araç {idx+1}")


nx.draw_networkx_nodes(G, pos, nodelist=teslimat_idleri, node_color='#2c3e50', node_size=30, alpha=0.6)
nx.draw_networkx_nodes(G, pos, nodelist=[0], node_color='red', node_size=200, edgecolors='black')

plt.title(f"Rota Çözümü ve Araç Renk Dağılımı", fontsize=14, pad=15)


plt.legend(title="Araç Renk Anahtarı", bbox_to_anchor=(1.05, 1), loc='upper left', frameon=True, fontsize='small')


info_text = f"Toplam Mesafe: {toplam_yol:.2f} km\nAraç Sayısı: {len(nihai_rotalar)}"
plt.gca().text(0.02, 0.02, info_text, transform=plt.gca().transAxes, 
               bbox=dict(facecolor='white', alpha=0.8, edgecolor='gray'))

plt.tight_layout()
plt.show()