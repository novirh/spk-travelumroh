import streamlit as st
import pandas as pd
import numpy as np

# --- KONFIGURASI HALAMAN ---
st.set_page_config(page_title="SPK Umroh Editable", layout="wide")

# --- INISIALISASI DATA (SESSION STATE) ---
# Kita menggunakan session_state agar data tidak reset saat tombol ditekan
if 'df_alternatif' not in st.session_state:
    data_alt = {
        'Kode': ['A1', 'A2', 'A3', 'A4', 'A5', 'A6', 'A7', 'A8'],
        'Alternatif': [
            'Umroh Fantastic', 'Umroh Promo Fantastic', 'Umroh Reguler 3', 
            'Umroh Promo Reguler', 'Umroh Plus Dubai', 'Umroh Reguler 5', 
            'Umroh Super Reguler', 'Umroh Plus Turki'
        ],
        'C1 (Durasi)': [3, 3, 3, 3, 5, 3, 3, 5],
        'C2 (Hotel)': [4, 5, 2, 1, 3, 4, 5, 3],
        'C3 (Harga)': [1, 3, 1, 1, 3, 3, 5, 3],
        'C4 (Maskapai)': [3, 3, 3, 2, 5, 3, 3, 4],
        'C5 (Bonus)': [5, 5, 3, 3, 5, 5, 5, 5]
    }
    st.session_state.df_alternatif = pd.DataFrame(data_alt)

if 'df_kriteria' not in st.session_state:
    data_crit = {
        'Kode Kriteria': ['C1 (Durasi)', 'C2 (Hotel)', 'C3 (Harga)', 'C4 (Maskapai)', 'C5 (Bonus)'],
        'Bobot': [0.2667, 0.2000, 0.3333, 0.1333, 0.0667],
        'Sifat': ['cost', 'benefit', 'cost', 'benefit', 'benefit']
    }
    st.session_state.df_kriteria = pd.DataFrame(data_crit)

# --- FUNGSI RESET DATA ---
def reset_data():
    st.session_state.pop('df_alternatif')
    st.session_state.pop('df_kriteria')
    st.rerun()

# --- FUNGSI PERHITUNGAN SAW ---
def calculate_saw(df, weights, attributes):
    df_norm = df.copy()
    # Identifikasi kolom kriteria dari keys weights
    criteria_cols = list(weights.keys())
    
    # 1. Normalisasi
    for col in criteria_cols:
        # Konversi ke numerik untuk menjaga keamanan perhitungan
        df_norm[col] = pd.to_numeric(df_norm[col])
        
        if attributes[col] == 'benefit':
            if df_norm[col].max() == 0: val = 0 
            else: val = df_norm[col] / df_norm[col].max()
            df_norm[col] = val
        else: # Cost
            if df_norm[col].min() == 0: val = 0 
            else: val = df_norm[col].min() / df_norm[col]
            df_norm[col] = val
            
    # 2. Perangkingan (Preferensi)
    df_norm['Nilai Preferensi'] = 0
    for col in criteria_cols:
        df_norm['Nilai Preferensi'] += df_norm[col] * weights[col]
        
    df_norm['Ranking'] = df_norm['Nilai Preferensi'].rank(ascending=False).astype(int)
    return df_norm.sort_values(by='Ranking')

# --- FUNGSI PERHITUNGAN TOPSIS ---
def calculate_topsis(df, weights, attributes):
    df_topsis = df.copy()
    criteria_cols = list(weights.keys())
    
    # Konversi ke numerik
    for col in criteria_cols:
        df_topsis[col] = pd.to_numeric(df_topsis[col])

    # 1. Normalisasi Matriks (Vector Normalization)
    norm_matrix = df_topsis[criteria_cols].apply(lambda x: x / np.sqrt(np.sum(x**2)) if np.sum(x**2) != 0 else 0)
    
    # 2. Matriks Normalisasi Terbobot
    weighted_matrix = norm_matrix.copy()
    for col in criteria_cols:
        weighted_matrix[col] = weighted_matrix[col] * weights[col]
        
    # 3. Menentukan Solusi Ideal Positif (A+) dan Negatif (A-)
    ideal_positive = {}
    ideal_negative = {}
    
    for col in criteria_cols:
        if attributes[col] == 'benefit':
            ideal_positive[col] = weighted_matrix[col].max()
            ideal_negative[col] = weighted_matrix[col].min()
        else: # Cost
            ideal_positive[col] = weighted_matrix[col].min()
            ideal_negative[col] = weighted_matrix[col].max()
            
    # 4. Menghitung Jarak (Separation Measures)
    distance_positive = []
    distance_negative = []
    
    for i in range(len(weighted_matrix)):
        pos_dist = 0
        neg_dist = 0
        for col in criteria_cols:
            pos_dist += (weighted_matrix.iloc[i][col] - ideal_positive[col]) ** 2
            neg_dist += (weighted_matrix.iloc[i][col] - ideal_negative[col]) ** 2
        distance_positive.append(np.sqrt(pos_dist))
        distance_negative.append(np.sqrt(neg_dist))
        
    # 5. Nilai Preferensi V
    preferences = []
    for i in range(len(distance_positive)):
        if (distance_negative[i] + distance_positive[i]) == 0:
            v = 0
        else:
            v = distance_negative[i] / (distance_negative[i] + distance_positive[i])
        preferences.append(v)
        
    df_topsis['D+'] = distance_positive
    df_topsis['D-'] = distance_negative
    df_topsis['Nilai Preferensi (V)'] = preferences
    df_topsis['Ranking'] = df_topsis['Nilai Preferensi (V)'].rank(ascending=False).astype(int)
    
    return df_topsis.sort_values(by='Ranking'), weighted_matrix

# --- UI APLIKASI UTAMA ---
st.title("🕋 SPK Umroh (Editable)")
st.markdown("Edit data di bawah ini langsung pada tabel, lalu klik tombol hitung.")

with st.expander("ℹ️ Cara Penggunaan"):
    st.write("1. **Edit Kriteria**: Ubah bobot atau sifat (Cost/Benefit) di tabel kiri.")
    st.write("2. **Edit Alternatif**: Ubah nilai skor paket umroh di tabel kanan. Anda bisa klik baris kosong di bawah untuk menambah data.")
    st.write("3. **Tombol Reset**: Mengembalikan data ke kondisi awal.")

# --- BAGIAN EDIT DATA ---
col_input1, col_input2 = st.columns([1, 2])

with col_input1:
    st.subheader("1. Edit Kriteria & Bobot")
    # Editor untuk Kriteria
    edited_criteria = st.data_editor(
        st.session_state.df_kriteria,
        column_config={
            "Sifat": st.column_config.SelectboxColumn(
                "Sifat",
                options=["benefit", "cost"],
                required=True,
            ),
            "Bobot": st.column_config.NumberColumn(
                "Bobot",
                min_value=0.0,
                max_value=1.0,
                step=0.01,
                format="%.4f"
            )
        },
        num_rows="dynamic",
        key="editor_kriteria"
    )
    
    # Validasi Total Bobot
    total_bobot = edited_criteria['Bobot'].sum()
    if not (0.99 <= total_bobot <= 1.01):
        st.warning(f"⚠️ Total Bobot saat ini: {total_bobot:.4f}. Idealnya total adalah 1.0")
    else:
        st.success(f"✅ Total Bobot: {total_bobot:.4f}")

with col_input2:
    st.subheader("2. Edit Data Alternatif")
    # Editor untuk Alternatif
    edited_alternatives = st.data_editor(
        st.session_state.df_alternatif,
        num_rows="dynamic", # Mengizinkan user menambah baris
        key="editor_alternatif"
    )

if st.button("🔄 Reset ke Data Default"):
    reset_data()

st.divider()

# --- PROSES DATA DARI EDITOR ---
# Mengubah DataFrame Kriteria menjadi Dictionary agar bisa diproses fungsi
try:
    # Mapping Kriteria -> Bobot
    weights_dict = dict(zip(edited_criteria['Kode Kriteria'], edited_criteria['Bobot']))
    # Mapping Kriteria -> Sifat
    attributes_dict = dict(zip(edited_criteria['Kode Kriteria'], edited_criteria['Sifat']))
    
    # Pastikan kolom di Alternatif sesuai dengan Kode Kriteria
    valid_cols = [col for col in edited_criteria['Kode Kriteria'] if col in edited_alternatives.columns]
    
    if len(valid_cols) != len(edited_criteria):
        st.error("⚠️ Nama Kolom di Tabel Alternatif harus sama persis dengan 'Kode Kriteria'.")
    else:
        # Tombol Hitung
        st.header("3. Hasil Perhitungan")
        tab_saw, tab_topsis = st.tabs(["📊 Hasil SAW", "📈 Hasil TOPSIS"])

        with tab_saw:
            if st.button("Hitung SAW", type="primary"):
                # Filter hanya kolom yang relevan untuk perhitungan + kolom identitas
                cols_to_use = ['Kode', 'Alternatif'] + valid_cols
                df_calc = edited_alternatives[cols_to_use].copy()
                
                # Proses
                res_saw = calculate_saw(df_calc, weights_dict, attributes_dict)
                
                st.subheader("Perankingan SAW")
                st.dataframe(res_saw.style.format(precision=4, subset=valid_cols + ['Nilai Preferensi']), use_container_width=True)
                
                best_saw = res_saw.iloc[0]['Alternatif']
                st.success(f"🏆 Rekomendasi Terbaik (SAW): **{best_saw}**")

        with tab_topsis:
            if st.button("Hitung TOPSIS", type="primary"):
                cols_to_use = ['Kode', 'Alternatif'] + valid_cols
                df_calc = edited_alternatives[cols_to_use].copy()
                
                res_topsis, weighted_mat = calculate_topsis(df_calc, weights_dict, attributes_dict)
                
                st.subheader("Matriks Terbobot (Y)")
                st.dataframe(weighted_mat.style.format(precision=4), use_container_width=True)
                
                st.subheader("Perankingan TOPSIS")
                st.dataframe(res_topsis.style.format(precision=4, subset=['D+', 'D-', 'Nilai Preferensi (V)']), use_container_width=True)
                
                best_topsis = res_topsis.iloc[0]['Alternatif']
                st.success(f"🏆 Rekomendasi Terbaik (TOPSIS): **{best_topsis}**")

except Exception as e:
    st.error(f"Terjadi kesalahan dalam data input. Pastikan angka valid dan kolom sesuai.\nError: {e}")