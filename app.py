import streamlit as st
import pandas as pd
import io
import os

# Konfiguracja strony
st.set_page_config(page_title="Generator CSV z Excela", layout="wide")

# Inicjalizacja "pamięci" aplikacji (Session State) dla ustawień domyślnych
if 'saved_columns' not in st.session_state:
    st.session_state.saved_columns = []
if 'saved_mapping' not in st.session_state:
    st.session_state.saved_mapping = {}

st.title("🛠️ Konwerter i Edytor Danych")
st.write("Wgraj plik (Excel, CSV, XML), wybierz kolumny, zmień ich nazwy i pobierz gotowy plik.")

# 1. Wgrywanie pliku (z obsługą XML)
uploaded_file = st.file_uploader("Wybierz plik (.xlsx, .xls, .csv, .xml)", type=["xlsx", "xls", "csv", "xml"])

if uploaded_file is not None:
    try:
        # Pobranie oryginalnej nazwy pliku bez rozszerzenia
        original_name = os.path.splitext(uploaded_file.name)[0]

        # Bezpieczne wczytywanie pliku w zależności od formatu
        if uploaded_file.name.endswith('.csv'):
            file_content = uploaded_file.getvalue()
            df = pd.read_csv(io.BytesIO(file_content), sep=';', encoding='utf-8')
            if len(df.columns) == 1:
                df = pd.read_csv(io.BytesIO(file_content), sep=',', encoding='utf-8')
        elif uploaded_file.name.endswith('.xml'):
            df = pd.read_xml(uploaded_file)
        else:
            df = pd.read_excel(uploaded_file)
        
        st.subheader("1. Podgląd oryginalnych danych")
        st.dataframe(df.head())
        
        # 2. Wybór kolumn do zachowania
        st.subheader("2. Wybierz kolumny")
        all_columns = df.columns.tolist()
        
        # Sprawdzenie, które z zapisanych kolumn faktycznie istnieją w nowo wgranym pliku
        default_cols = [col for col in st.session_state.saved_columns if col in all_columns]
        
        # Pole wyboru - zaciąga zapamiętane kolumny, jeśli istnieją w tym pliku
        selected_columns = st.multiselect(
            "Wybierz kolumny, które chcesz zostawić w nowym pliku:",
            options=all_columns,
            default=default_cols 
        )
        
        # Dalsza część aplikacji pojawia się tylko, jeśli wybrano jakieś kolumny
        if selected_columns:
            df_filtered = df[selected_columns].copy()
            
            # 3. Zmiana nazw kolumn
            st.subheader("3. Zmień nazwy kolumn (opcjonalnie)")
            st.write("Wpisz nową nazwę w polu obok starej. Jeśli nazwa jest okej, po prostu ją zostaw.")
            
            col_names_mapping = {}
            cols = st.columns(3)
            
            for i, col in enumerate(selected_columns):
                with cols[i % 3]:
                    # Zaciąganie zapamiętanej nowej nazwy z pamięci (jeśli jej brak, wstawia oryginalną)
                    saved_new_name = st.session_state.saved_mapping.get(col, col)
                    new_name = st.text_input(f"Nowa nazwa dla '{col}'", value=saved_new_name, key=f"rename_{col}")
                    col_names_mapping[col] = new_name
            
            st.write("---")
            # Przycisk zapisu ustawień
            if st.button("💾 Zapisz te ustawienia jako domyślne"):
                st.session_state.saved_columns = selected_columns
                st.session_state.saved_mapping = col_names_mapping
                st.success("✅ Ustawienia zapisane! Gdy wgrasz kolejny plik, aplikacja spróbuje automatycznie odtworzyć te wybory.")
            st.write("---")

            # Aplikowanie nowych nazw
            df_final = df_filtered.rename(columns=col_names_mapping)
            
            st.subheader("4. Podgląd gotowych danych")
            st.dataframe(df_final.head())
            
            # 5. Pobieranie w różnych formatach
            st.subheader("5. Pobierz plik")
            
            # Wybór formatu zapisu (dodano XML)
            format_opcji = st.radio(
                "Wybierz format docelowy:", 
                ["CSV", "Excel (.xlsx)", "JSON", "XML"], 
                horizontal=True
            )
            
            # Przygotowanie pliku i dynamicznej nazwy
            if format_opcji == "CSV":
                file_data = df_final.to_csv(index=False).encode('utf-8')
                file_name = f"{original_name}_new.csv"
                mime_type = "text/csv"
                
            elif format_opcji == "Excel (.xlsx)":
                buffer = io.BytesIO()
                with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                    df_final.to_excel(writer, index=False)
                file_data = buffer.getvalue()
                file_name = f"{original_name}_new.xlsx"
                mime_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                
            elif format_opcji == "JSON":
                file_data = df_final.to_json(orient="records", force_ascii=False).encode('utf-8')
                file_name = f"{original_name}_new.json"
                mime_type = "application/json"
                
            else: # XML
                file_data = df_final.to_xml(index=False).encode('utf-8')
                file_name = f"{original_name}_new.xml"
                mime_type = "application/xml"
            
            # Przycisk pobierania
            st.download_button(
                label=f"📥 Pobierz '{file_name}'",
                data=file_data,
                file_name=file_name,
                mime=mime_type,
            )
        else:
            st.info("☝️ Wybierz przynajmniej jedną kolumnę z listy powyżej, aby przejść do edycji i pobierania.")

    except Exception as e:
        st.error(f"Wystąpił błąd podczas przetwarzania pliku: {e}")