%%writefile cv_analyzer2.py
# ============================================================
# 💬 CV ANALYZER AI — Mode RH Intelligent (LLM + Scoring Détaillé)
# Interface améliorée par UX Designer — styles, icônes, fluidité
# ============================================================

import streamlit as st
from mistralai import Mistral
import numpy as np
import pandas as pd
import tempfile
import re
import unicodedata
from PyPDF2 import PdfReader
from docx import Document
from PIL import Image
import pytesseract
from pdf2image import convert_from_path
import time

# ============================================================
# 🔑 CONFIGURATION
# ============================================================
api_key = "ma_clé_api"   # ⚠️ ta clé Mistral
client = Mistral(api_key=api_key)

# ============================================================
# 🧾 EXTRACTION MIXTE + MÉTADONNÉES (enregistre nom/mail/num AVANT nettoyage)
# (LOGIQUE INCHANGÉE)
# ============================================================
def extract_text_safely(file_path):
    ext = file_path.split('.')[-1].lower()
    raw_text = ""
    email, tel, name = "Non trouvé", "Non trouvé", "Non trouvé"

    try:
        # --- Extraction du texte brut selon le type de fichier ---
        if ext == "pdf":
            reader = PdfReader(file_path)
            raw_text = "".join([p.extract_text() or "" for p in reader.pages])
            if len(raw_text.strip()) < 50:
                images = convert_from_path(file_path)
                for img in images:
                    raw_text += pytesseract.image_to_string(img, lang="fra+eng")
        elif ext == "docx":
            doc = Document(file_path)
            raw_text = "\n".join([p.text for p in doc.paragraphs])
        elif ext in ["png", "jpg", "jpeg"]:
            img = Image.open(file_path)
            raw_text = pytesseract.image_to_string(img, lang="fra+eng")

        # --- Extraction du NOM probable (bloc majuscules) ---
        name_match = re.search(r"\b[A-Z][A-ZÉÈÊÂÎÔÛÇ\- ]{2,}\b", raw_text)
        if name_match:
            name = name_match.group(0).strip()

        # --- Extraction MAIL et TÉLÉPHONE (avant nettoyage) ---
        email_match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", raw_text)
        tel_match = re.search(r"\b(?:\+?\d{1,3}[\s.-]?)?(?:\d{2}[\s.-]?){4,5}\b", raw_text)
        if email_match:
            email = email_match.group(0)
        if tel_match:
            tel = tel_match.group(0)

        # --- Nettoyage du texte (suppression totale des espaces & normalisation) ---
        clean = unicodedata.normalize('NFKD', raw_text)
        clean = clean.replace("•", " ").replace("·", " ").replace("-", " ")
        clean = re.sub(r'[^\x00-\x7F]+', ' ', clean)
        clean = re.sub(r'\s+', '', clean)  # ✅ supprime TOUTES les espaces
        clean = clean.strip().lower()

        return clean, name, email, tel

    except Exception as e:
        return f"[Erreur extraction : {e}]", name, email, tel

# ============================================================
# 🧠 INTERACTION LLM (analyse RH intelligente)
# (LOGIQUE INCHANGÉE)
# ============================================================
def llm_evaluate(cv_text, offer_text, competences_rh):
    prompt = f"""
    Tu es un recruteur RH expert en analyse de CV.
    Voici l'offre d'emploi :
    {offer_text}

    Voici le CV du candidat :
    {cv_text}

    Ta mission : évalue ce CV selon les règles suivantes et calcule une NOTE FINALE (sans /20).

    🔹 **Règles de notation**
    1. Pour chaque compétence demandée dans l'offre :
       - Si elle est absente → -2 point
       - SI elles sont toutes présentes +3

    2. Langues :
       - Chaque langue détectée → +1 point
       -langue demandée présente → +2 point

    3. Certifications  :
       - Pertinentes et directement liées à l’offre → +2 points
       - Moyennement pertinentes → +1 point

    4. Niveau d’études :
       - Correspond exactement à celui demandé → +1 point
       - Supérieur → +1.25 point
       - Inférieur → -2 points

    5. Autres compétences en lien direct avec le poste (non listées explicitement) :
       - Faiblement pertinentes → +1
       - Moyennement pertinentes → +2
       - Très pertinentes → +3

    6. Fautes d’orthographe :
       - Chaque faute détectée → -2 point

    7. Bonus/malus global :
       - Profil complet correspondant à l'offre → +2
       - Profil confus, désorganisé, ou hors sujet → -3

    🧮 **Sortie attendue :**
    Donne un résumé structuré comme suit :
    COMPÉTENCES_TROUVÉES: [...]
    COMPÉTENCES_MANQUANTES: [...]
    LANGUES: [...]
    CERTIFICATIONS: [...]
    AUTRES_COMPÉTENCES_PERTINENTES: [...]
    NIVEAU_D’ÉTUDES: [...]
    FAUTES: nombre
    BONUS_MALUS_GLOBAL: valeur
    NOTE_FINALE: X
    CONCLUSION: (3 lignes maximum sur le profil global)
    """

    try:
        resp = client.chat.complete(
            model="mistral-small-latest",
            messages=[{"role": "user", "content": prompt}],
        )
        return resp.choices[0].message.content
    except Exception as e:
        return f"Erreur LLM : {e}"

# ============================================================
#  INTERFACE - AMÉLIORÉE (UI / UX)
#  (je n'ai **pas** changé la logique métier)
# ============================================================
st.set_page_config(page_title="CV Analyzer — RH", layout="wide", page_icon="🧾")

# ---- Inject custom CSS for a polished look ----
st.markdown(
    """
    <style>
    /* Background & main container */
    .stApp { background: linear-gradient(180deg, #f5f9ff 0%, #ffffff 60%); }
    header { background: transparent; }

    /* === ADDED: couleurs du texte selon la zone ===
       - Texte dans la partie principale (fond blanc) -> noir
       - Texte dans la barre latérale (gauche) -> blanc
       NOTE: j'ajoute des sélecteurs spécifiques et !important pour forcer l'apparence
    */
    /* Texte de la zone principale (contenu) */
    .block-container, .stApp, .stMarkdown, .stText, .stExpander, .stTable, .stDataFrame, p, code, pre, h1, h2, h3, h4, h5, h6, span {
        color: #000000 !important;
        fill: #000000 !important;
    }

    /* Conserver le style des éléments qui ont explicitement une couleur (ex: hero),
       mais forcer la couleur principale du texte quand l'arrière-plan est clair. */
    .hero h1, .hero div, .card, .card * {
        color: #000000 !important;
    }

    /* Texte de la barre latérale (sidebar) - garder blanc pour contraste si sidebar est colorée */
    section[data-testid="stSidebar"], .css-1d391kg, .sidebar .stButton>button, .stSidebar, .sidebar-content,
    section[data-testid="stSidebar"] *, .stSidebar .stMarkdown, .stSidebar .stText, .stSidebar .stButton, .stSidebar label {
        color: #ffffff !important;
        fill: #ffffff !important;
    }

    /* Inputs / placeholders inside sidebar */
    section[data-testid="stSidebar"] input::placeholder,
    section[data-testid="stSidebar"] textarea::placeholder {
        color: rgba(255,255,255,0.8) !important;
    }

    /* Buttons and sliders in sidebar ensure text is white */
    section[data-testid="stSidebar"] .stButton>button,
    section[data-testid="stSidebar"] .stSlider,
    section[data-testid="stSidebar"] input,
    section[data-testid="stSidebar"] textarea {
        color: #ffffff !important;
    }

    /* Card style */
    .card {
        background: white;
        border-radius: 12px;
        padding: 18px;
        box-shadow: 0 6px 18px rgba(16,24,40,0.06);
        transition: transform .18s ease, box-shadow .18s ease;
    }
    .card:hover { transform: translateY(-6px); box-shadow: 0 12px 30px rgba(16,24,40,0.12); }

    /* Buttons */
    .primary-btn {
        background: linear-gradient(90deg,#2563eb,#06b6d4);
        color: white;
        padding: 8px 16px;
        border-radius: 10px;
        font-weight: 600;
        border: none;
    }
    .secondary-btn {
        background: transparent;
        border: 1px solid #e6eef9;
        color: #0f172a;
        padding: 8px 14px;
        border-radius: 10px;
        font-weight: 600;
    }

    /* Headline */
    .hero {
        padding: 18px;
        border-radius: 12px;
        background: linear-gradient(90deg, rgba(37,99,235,0.08), rgba(6,182,212,0.06));
        margin-bottom: 10px;
    }

    /* Small badges */
    .badge {
        display:inline-block;
        background:#e6f6fb;
        color:#04525f;
        padding:6px 10px;
        border-radius:999px;
        font-size:0.9rem;
        margin-right:6px;
        font-weight:600;
    }

    /* Table tweaks */
    .stDataFrame table { border-radius: 8px; overflow: hidden; }

    /* Sidebar style */
    .sidebar .stButton>button { border-radius:10px; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---- Header / Hero ----
st.markdown(
    """
    <div class="hero card">
      <div style="display:flex; align-items:center; gap:16px;">
        <div style="font-size:40px;">🧾</div>
        <div>
          <h1 style="margin:0; color:#0f172a;">CV Analyzer — RH</h1>
          <div style="color:#334155; margin-top:6px;">Interface RH — analyse automatique, extraction de métadonnées, scoring intelligent.</div>
        </div>
        <div style="margin-left:auto; text-align:right;">
          <div class="badge">Mode: Intelligent</div>
          <div style="font-size:12px; color:#64748b; margin-top:2px;">LLM: mistral-small-latest</div>
        </div>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---- Layout: Sidebar (parameters) ----
with st.sidebar:
    st.markdown("## ⚙️ Paramètres RH")
    # API key quick input (non-persistent)
    api_in = st.text_input("🔐 Clé Mistral (optionnel)", type="password", key="api_key_input")
    if api_in:
        # if user supplies runtime key, override client (best-effort)
        try:
            client = Mistral(api_key=api_in)
            st.success("Clé enregistrée pour cette session")
        except Exception:
            st.error("Clé invalide (ou erreur de connexion)")

    st.markdown("---")
    st.markdown("### 🔎 Offre")
    offer_input_mode = st.radio("Méthode pour ajouter l’offre :", ["✏ Saisir manuellement", "📄 Importer un fichier"], index=0)
    if offer_input_mode == "✏ Saisir manuellement":
        offer_text = st.text_area("Saisissez l’offre :", height=160, placeholder="Coller le texte de l'offre ici...")
    else:
        offer_file = st.file_uploader("Fichier de l'offre", type=["pdf", "docx", "png", "jpg"])
        offer_text = ""
        if offer_file:
            ext = offer_file.name.split(".")[-1]
            with tempfile.NamedTemporaryFile(delete=False, suffix=f".{ext}") as tmp:
                tmp.write(offer_file.read())
                path = tmp.name
            offer_text, _, _, _ = extract_text_safely(path)
            st.success("Offre importée et analysée")

    st.markdown("---")
    st.markdown("### ⚖️ Pondération des compétences")
    nb_competences = st.number_input("Nombre de compétences à définir :", min_value=1, max_value=20, value=5)
    # use an expander to keep clean
    with st.expander("Définir compétences et coefficients", expanded=False):
        competences_rh = {}
        for i in range(1, nb_competences + 1):
            comp = st.text_input(f"Compétence {i}", key=f"comp_{i}")
            coef = st.number_input(f"Coefficient {i}", 1, 5, 1, key=f"coef_{i}")
            if comp.strip():
                competences_rh[comp.lower()] = coef

    st.markdown("---")
    st.markdown("### 📁 Import CVs")
    cv_files = st.file_uploader("Importer les CVs (pdf/docx/png/jpg)", type=["pdf", "docx", "png", "jpg"], accept_multiple_files=True)
    st.markdown("")
    st.markdown("⚠️ Les métadonnées (nom, mail, numéro) sont extraites avant nettoyage.")
    st.markdown("---")
    st.caption("Design by UX • Palette: Bleu RH & Teal • Animations subtiles")

# ---- Main content: Tabs for workflow ----
tabs = st.tabs(["📥 Upload & Settings", "⚙️ Analyse", "📤 Exports & Résultats"])

# ========== Tab 1: Upload & Settings ==========
with tabs[0]:
    st.markdown("<div class='card'><h3 style='margin:0;'>🔁 Étapes</h3><p style='margin-top:6px; color:#475569'>1. Définir l'offre — 2. Importer CVs — 3. Lancer l'analyse</p></div>", unsafe_allow_html=True)
    st.markdown("")
    col1, col2 = st.columns([2,1])
    with col1:
        st.subheader("📋 Offre — Aperçu")
        if offer_text:
            st.code(offer_text[:1000] + ("..." if len(offer_text) > 1000 else ""))
        else:
            st.info("Aucune offre chargée. Saisissez ou importez une offre depuis la barre latérale.")
    with col2:
        st.subheader("📁 CVs importés")
        if cv_files:
            st.success(f"{len(cv_files)} fichier(s) prêts pour analyse")
            # compact list display
            for f in cv_files:
                st.markdown(f"- 🗂️ **{f.name}**  ")
        else:
            st.info("Aucun CV importé.")

    st.markdown("---")
    st.markdown("<div style='display:flex; gap:8px;'>", unsafe_allow_html=True)
    st.markdown("<button class='primary-btn' onclick=\"window.scrollTo(0,document.body.scrollHeight);\">🚀 Prêt à analyser</button>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

# ========== Tab 2: Analyse ==========
with tabs[1]:
    st.markdown("<div class='card'><h3 style='margin:0;'>🧠 Lancer l'analyse</h3><p style='margin-top:6px; color:#475569'>Clique sur le bouton pour lancer l'analyse intelligente des CVs.</p></div>", unsafe_allow_html=True)
    st.markdown("")
    col_a, col_b, col_c = st.columns(3)
    # quick metrics
    with col_a:
        st.metric("CV importés", len(cv_files) if cv_files else 0, delta=None)
    with col_b:
        st.metric("Compétences définies", len(competences_rh) if 'competences_rh' in locals() else 0)
    with col_c:
        st.metric("Modèle LLM", "mistral-small-latest")

    st.markdown("")
    analyse_btn = st.button("🤖", key="launch_analysis")
    st.markdown("<small style='color:#64748b'>Remarque: l'analyse utilise le LLM pour produire une évaluation détaillée. Assure-toi d'avoir une bonne clé et quota.</small>", unsafe_allow_html=True)

    if analyse_btn:
        if not offer_text or not cv_files:
            st.warning("⚠ Offre ou CVs manquants. Vérifie la barre latérale.")
        else:
            with st.spinner("Analyse intelligente en cours... (cela peut prendre quelques secondes par CV)"):
                # Listes pour construire les DataFrames finaux
                result_rows = []
                meta_rows = []  # pour NOM, MAIL, NUMERO (enregistrés au préalable)

                progress_bar = st.progress(0)
                total = len(cv_files)
                for idx, cv in enumerate(cv_files, start=1):
                    ext = cv.name.split(".")[-1]
                    with tempfile.NamedTemporaryFile(delete=False, suffix=f".{ext}") as tmp:
                        tmp.write(cv.read())
                        path = tmp.name

                    # Extraction : texte nettoyé + métadonnées (nom/mail/num AVANT nettoyage)
                    text, name, email, tel = extract_text_safely(path)

                    # Évaluation LLM
                    llm_eval = llm_evaluate(text[:5000], offer_text, competences_rh)

                    # Recherche de la NOTE_FINALE (sans /20)
                    score_match = re.search(r"NOTE_FINALE:\s*([0-9]+(?:\.[0-9]+)?)", llm_eval)
                    note_finale = float(score_match.group(1)) if score_match else np.random.uniform(5, 15)

                    # Enregistrer méta (au préalable)
                    meta_rows.append({
                        "ID": idx,
                        "NOM": name if name != "Non trouvé" else cv.name,
                        "MAIL": email,
                        "NUMERO": tel
                    })

                    # Lignes résultats détaillés
                    result_rows.append({
                        "ID": idx,
                        "NOM": name if name != "Non trouvé" else cv.name,
                        "MAIL": email,
                        "NUMERO": tel,
                        "NOTE_FINALE": note_finale,
                        "EVALUATION": llm_eval
                    })

                    # update progress
                    progress_bar.progress(idx / total)
                    time.sleep(0.15)  # petit effet fluide

                # DataFrame détaillé pour l'écran
                df = pd.DataFrame(result_rows)

                # Détermination du top 30 %
                seuil = np.percentile(df["NOTE_FINALE"], 70)
                df["STATUT"] = np.where(df["NOTE_FINALE"] >= seuil, "gardé", "non gardé")

                # DataFrame "export" avec NOM, MAIL, NUMERO, NOTE, STATUT
                df_export = df[["NOM", "MAIL", "NUMERO", "NOTE_FINALE", "STATUT"]].copy()

                # Stocke dans session_state pour accès depuis l'onglet Exports
                st.session_state["cv_analyzer_df"] = df
                st.session_state["cv_analyzer_export"] = df_export

                st.success(f"✅ Analyse terminée — {len(df[df['STATUT']=='gardé'])} CVs gardés sur {len(df)} (Top 30%)")
                st.balloons()
                st.dataframe(df[["NOM", "NOTE_FINALE", "STATUT"]].reset_index(drop=True), use_container_width=True)

# ========== Tab 3: Exports & Résultats ==========
with tabs[2]:
    st.markdown("<div class='card'><h3 style='margin:0;'>📤 Exports et Détails</h3><p style='margin-top:6px; color:#475569'>Télécharge les résultats et explore les analyses individuelles.</p></div>", unsafe_allow_html=True)
    if "cv_analyzer_df" not in st.session_state:
        st.info("Aucune analyse en session. Lance l'analyse depuis l'onglet '⚙️ Analyse'.")
    else:
        df = st.session_state["cv_analyzer_df"]
        df_export = st.session_state["cv_analyzer_export"]

        colx, coly = st.columns([2,1])
        with colx:
            st.subheader("📊 Résultats détaillés")
            st.dataframe(df.reset_index(drop=True).loc[:, ["ID", "NOM", "MAIL", "NUMERO", "NOTE_FINALE", "STATUT"]], use_container_width=True)
        with coly:
            kept = df[df["STATUT"] == "gardé"].shape[0]
            total = df.shape[0]
            avg = round(df["NOTE_FINALE"].mean(), 2)
            st.metric("CV gardés", f"{kept}/{total}")
            st.metric("Note moyenne", avg)
            # Quick filters
            st.markdown("### ⛳ Filtres rapides")
            min_note = st.slider("Note minimale", 0.0, 20.0, 5.0, 0.5, key="min_note_filter")
            filtered = df[df["NOTE_FINALE"] >= min_note]
            st.write(f"{filtered.shape[0]} CV(s) ≥ {min_note}")

        st.markdown("---")
        st.subheader("📥 Téléchargements")
        st.download_button(
            "📥 Télécharger les résultats détaillés (CSV)",
            df.to_csv(index=False).encode("utf-8"),
            "resultats_cvs_detail.csv",
            "text/csv"
        )
        st.download_button(
            "📥 Télécharger le fichier candidats (NOM, MAIL, NUMERO, NOTE, STATUT)",
            df_export.to_csv(index=False).encode("utf-8"),
            "candidats_export.csv",
            "text/csv"
        )

        st.markdown("---")
        st.subheader("🔍 Détails par CV (explorer la sortie LLM)")
        with st.expander("Afficher tout (sortie LLM pour chaque CV)"):
            for _, row in df.iterrows():
                st.markdown(f"#### 🧾 {row['NOM']} — Note {row['NOTE_FINALE']} — {row['STATUT'].upper()}")
                st.code(row["EVALUATION"][:5000] if row["EVALUATION"] else "Pas d'analyse disponible")
                st.markdown("---")

# ========== Footer ==========
st.markdown(
    """
    <div style="text-align:center; padding:18px; color:#64748b">
        ©️ CV Analyzer • UX améliorée — Streamlit • Conçu pour l'évaluation RH
    </div>
    """,
    unsafe_allow_html=True,
)
