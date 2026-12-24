import requests
import streamlit as st
import pandas as pd
import json
# from settings import REFERENCE_VAT_DATA
# from supp import extract_fields_from_pdf_bytes, validate_against_reference_data
import os, requests

BACKEND_URL = "https://api.example.com"

st.set_page_config(page_title="VAT Document Verification", layout="wide")

st.title("📄 VAT Certificate Verification (PoC)")
st.caption("Upload a VAT certificate PDF. The app uses Gemini to extract 4 fields and validates them against the internal reference data.")

# CSS for styling
st.markdown("""
<style>
.section { margin: 2rem 0; }
.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 1rem; }
.kv { padding: 1rem; border: 1px solid #e5e7eb; border-radius: 8px; background: #f9fafb; }
.kv.rtl { direction: rtl; text-align: right; }
.label { font-size: 0.9rem; color: #4b5563; font-weight: 500; margin-bottom: 0.5rem; }
.value { font-size: 1rem; color: #111827; font-weight: 600; }
.value.mono { font-family: 'Courier New', Courier, monospace; }
.badge { padding: 0.5rem 1rem; border-radius: 9999px; font-weight: 600; }
.badge-pass { background: #ecfdf5; color: #065f46; }
.badge-fail { background: #fef2f2; color: #991b1b; }
.tbl { margin-top: 1rem; }
</style>
""", unsafe_allow_html=True)

# File uploader
uploaded_pdf = st.file_uploader("Upload VAT Certificate (PDF only)", type=["pdf"])

# ...existing code...

if uploaded_pdf:
    pdf_bytes = uploaded_pdf.read()

    # if st.button("Verify"):
    #     # STEP 1 — Extract fields from Gemini
    #     extracted = extract_fields_from_pdf_bytes(pdf_bytes, filename=uploaded_pdf.name)
    #     st.session_state["extracted"] = extracted
    if st.button("Verify"):
      try:
          resp = requests.post(
              f"{BACKEND_URL}/verify",
              files={"pdf": (uploaded_pdf.name, pdf_bytes, "application/pdf")},
              timeout=60,
          )
          resp.raise_for_status()
          data = resp.json()

          # Save what backend returned
          st.session_state["extracted"] = data["extracted"]
          st.session_state["rows"] = data["rows"]
          st.session_state["overall"] = data["overall"]

          st.success("Verification done. If it passed, WhatsApp will be sent from the backend.")
      except Exception as e:
          st.error(f"Backend error: {e}")
          st.stop()


    # Only proceed if extracted is available in session state
    extracted = st.session_state.get("extracted")
    if extracted:
        # STEP 2 — Display extracted fields
        st.subheader("Extracted Fields")

        name = extracted.get("taxpayer_name_ar", "") or "—"
        vat = extracted.get("vat_number", "") or "—"
        eff = extracted.get("registration_date", "") or "—"
        cr = extracted.get("cr_number", "") or "—"

        st.markdown(f"""
        <div class="section">
          <div class="grid">
            <div class="kv rtl">
              <div class="label">اسم المكلف (Taxpayer Name)</div>
              <div class="value">{name}</div>
            </div>
            <div class="kv">
              <div class="label">Effective Registration Date</div>
              <div class="value mono">{eff}</div>
            </div>
            <div class="kv">
              <div class="label">VAT Number</div>
              <div class="value mono">{vat}</div>
            </div>
            <div class="kv">
              <div class="label">CR Number</div>
              <div class="value mono">{cr}</div>
            </div>
          </div>
        </div>
        """, unsafe_allow_html=True)

        with st.expander("Raw JSON (for debugging)"):
            st.code(json.dumps(extracted, ensure_ascii=False, indent=2), language="json")

        # # STEP 3 — Validation
        # try:
        #     # df = pd.DataFrame(REFERENCE_VAT_DATA).fillna("")
            
        # except Exception as e:
        #     st.error(f"Failed to load reference data: {e}")
        #     st.stop()

        # rows, overall = validate_against_reference_data(extracted, df)
        
        rows = st.session_state.get("rows", [])
        overall = st.session_state.get("overall", "FAIL")
        st.subheader("Validation Result")
        if overall == "PASS":
            st.markdown('<span class="badge badge-pass">✅ PASS — all fields validated</span>', unsafe_allow_html=True)
        else:
            st.markdown('<span class="badge badge-fail">❌ FAIL — some fields did not validate</span>', unsafe_allow_html=True)

        table_df = pd.DataFrame(rows)[["field", "status", "extracted", "reference", "reason"]]
        def style_status(val):
            if val == "VALIDATED":
                return "background-color:#ecfdf5; color:#065f46; font-weight:600;"
            if val == "NOT VALIDATED":
                return "background-color:#fef2f2; color:#991b1b; font-weight:600;"
            return ""
        st.markdown('<div class="section tbl">', unsafe_allow_html=True)
        st.write("Per-field Details")
        # st.dataframe(table_df.style.applymap(style_status, subset=["status"]), use_container_width=True)
        st.dataframe(table_df.style.map(style_status, subset=["status"]), use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

        # Download JSON
        report = {"overall": overall, "fields": rows, "extracted_raw": extracted}
        st.download_button(
            "Download JSON report",
            data=json.dumps(report, ensure_ascii=False, indent=2),
            file_name="vat_verification_report.json",
            mime="application/json"
        )
# ...existing code...