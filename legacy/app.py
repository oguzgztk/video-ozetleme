import streamlit as st
import google.generativeai as genai
import os
import time
from pathlib import Path

# Sayfa yapılandırması
st.set_page_config(
    page_title="Ses Dosyası Özetleyici",
    page_icon="🎙️",
    layout="wide"
)

# Başlık
st.title("🎙️ Ses Dosyası Özetleyici")
st.markdown("---")

# Sidebar - API Key girişi
with st.sidebar:
    st.header("⚙️ Ayarlar")
    api_key = st.text_input(
        "Google Gemini API Key",
        type="password",
        help="Google AI Studio'dan alabileceğiniz API anahtarı"
    )
    
    if api_key:
        try:
            genai.configure(api_key=api_key)
            st.success("✅ API Key başarıyla yapılandırıldı!")
        except Exception as e:
            st.error(f"API Key yapılandırma hatası: {str(e)}")

# Ana içerik
if not api_key:
    st.warning("⚠️ Lütfen sidebar'dan Google Gemini API Key'inizi girin.")
    st.info("API Key'inizi [Google AI Studio](https://makersuite.google.com/app/apikey) adresinden alabilirsiniz.")
else:
    # Dosya yükleme
    uploaded_file = st.file_uploader(
        "Ses dosyanızı yükleyin",
        type=["mp3", "m4a", "wav", "wma", "flac", "ogg"],
        help="Desteklenen formatlar: MP3, M4A, WAV, WMA, FLAC, OGG"
    )
    
    if uploaded_file is not None:
        # Dosya bilgilerini göster
        file_details = {
            "Dosya Adı": uploaded_file.name,
            "Dosya Tipi": uploaded_file.type,
            "Dosya Boyutu": f"{uploaded_file.size / (1024*1024):.2f} MB"
        }
        
        with st.expander("📄 Dosya Bilgileri"):
            for key, value in file_details.items():
                st.write(f"**{key}:** {value}")
        
        # Analiz butonu
        analyze_button = st.button("🔍 Analiz Et", type="primary", use_container_width=True)
        
        if analyze_button:
            temp_file_path = None
            uploaded_file_obj = None
            
            try:
                # Progress bar başlat
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                # 1. Dosyayı geçici olarak kaydet
                status_text.text("📤 Dosya yükleniyor...")
                progress_bar.progress(10)
                
                # Geçici dosya adı oluştur
                file_extension = Path(uploaded_file.name).suffix
                temp_file_path = f"temp_audio{file_extension}"
                
                # Dosyayı diske kaydet
                with open(temp_file_path, "wb") as f:
                    f.write(uploaded_file.getbuffer())
                
                progress_bar.progress(30)
                
                # 2. Gemini'ye dosyayı yükle
                status_text.text("☁️ Dosya Gemini sunucularına yükleniyor...")
                
                uploaded_file_obj = genai.upload_file(path=temp_file_path)
                
                progress_bar.progress(50)
                
                # 3. Dosya işlenene kadar bekle (ACTIVE durumu)
                status_text.text("⏳ Dosya işleniyor, lütfen bekleyin...")
                
                while uploaded_file_obj.state.name == "PROCESSING":
                    time.sleep(2)
                    uploaded_file_obj = genai.get_file(uploaded_file_obj.name)
                    progress_bar.progress(60)
                
                if uploaded_file_obj.state.name != "ACTIVE":
                    st.error(f"Dosya yükleme hatası. Durum: {uploaded_file_obj.state.name}")
                    raise Exception(f"Dosya durumu: {uploaded_file_obj.state.name}")
                
                progress_bar.progress(70)
                status_text.text("🤖 AI analiz ediyor...")
                
                # 4. Modeli oluştur ve prompt gönder
                model = genai.GenerativeModel("gemini-2.5-flash")
                
                prompt = (
                    "Bu ses dosyasını dikkatlice dinle. Konuşulanları analiz et ve içeriği "
                    "maddeler halinde, başlıklarla organize edilmiş, anlaşılır ve kapsamlı bir "
                    "şekilde Türkçe olarak özetle."
                )
                
                progress_bar.progress(80)
                
                # İstek gönder
                response = model.generate_content([uploaded_file_obj, prompt])
                
                progress_bar.progress(100)
                status_text.text("✅ Analiz tamamlandı!")
                time.sleep(0.5)
                
                # Progress bar'ı temizle
                progress_bar.empty()
                status_text.empty()
                
                # 5. Sonuçları göster
                st.markdown("---")
                st.subheader("📝 Ses Dosyası Özeti")
                st.markdown(response.text)
                
                # İndirme butonu (opsiyonel)
                st.download_button(
                    label="📥 Özeti İndir",
                    data=response.text,
                    file_name=f"ozet_{Path(uploaded_file.name).stem}.txt",
                    mime="text/plain"
                )
                
            except Exception as e:
                st.error(f"❌ Hata oluştu: {str(e)}")
                st.exception(e)
            
            finally:
                # 6. Temizlik işlemleri
                try:
                    # Yerel temp dosyayı sil
                    if temp_file_path and os.path.exists(temp_file_path):
                        os.remove(temp_file_path)
                        st.sidebar.success("🧹 Geçici dosya temizlendi")
                    
                    # Gemini'deki dosyayı sil
                    if uploaded_file_obj:
                        try:
                            genai.delete_file(uploaded_file_obj.name)
                            st.sidebar.success("🧹 Sunucu dosyası temizlendi")
                        except Exception as delete_error:
                            st.sidebar.warning(f"Sunucu dosyası silinirken hata: {str(delete_error)}")
                
                except Exception as cleanup_error:
                    st.sidebar.warning(f"Temizlik hatası: {str(cleanup_error)}")

# Footer
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: gray;'>
        <p>Powered by Google Gemini AI • Streamlit</p>
    </div>
    """,
    unsafe_allow_html=True
)
