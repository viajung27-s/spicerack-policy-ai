import copy
import json
from datetime import datetime, date
import pandas as pd
import plotly.express as px
import streamlit as st
from monitor import fetch_federal_register_updates

st.set_page_config(page_title="RD Telehealth Policy Monitoring AI (Public Demo)", layout="wide")

@st.cache_data
def load_sanitized_data():
    with open("seed_data.json", "r") as f:
        raw_data = json.load(f)
    
    demo = copy.deepcopy(raw_data)

    # 1. Redact proprietary operational 'so what', strategic recommendations, and pharma links
    for pol in demo["policies"]:
        pol["route_to"] = "Compliance / RevCycle / BD (Role-Based Routing)"
        pol["so_what"] = "[Removed for confidentiality — Proprietary operational impact analysis translating policy shifts into business actions.]"
        pol["spicerack_recommendations"] = [
            "[Removed for confidentiality] Proprietary operational playbook & entity structuring steps.",
            "[Removed for confidentiality] Custom payer-mix & state expansion prioritization logic."
        ]
        for link in pol.get("primary_links", []):
            if "novonordisk" in link["url"] or "lilly.com" in link["url"]:
                link["label"] = "[Removed for confidentiality — Partner Portal Link]"
                link["url"] = "#confidential"

    # 2. Redact action_required in Page 1 deadlines table while preserving the column
    for dl in demo["deadlines"]:
        dl["action_required"] = "[Removed for confidentiality — Internal operational action steps & compliance deadlines triggered by regulatory milestones.]"

    # 3. Preserve original color grouping key for the map while redacting compact_status text
    for state_row in demo["states"]:
        state_row["_map_color_key"] = state_row["compact_status"]
        state_row["compact_status"] = "[Removed for confidentiality — Tracks state-by-state Dietitian Licensure Compact enactment status, privilege launch timelines, and expansion posture.]"
        if state_row["state"] == "IL":
            state_row["telehealth_notes"] = "Requires full state license; foreign entity & practice-act rules apply."

    # 4. Redact internal margin verdicts from ACCESS codes
    for code_row in demo["billing_codes_access"]:
        code_row["margin_verdict"] = "[Removed for confidentiality — Proprietary unit-economics & AI-to-RD staffing ratio model.]"

    # 5. Generalize payer strategies
    for payer_row in demo["payers"]:
        payer_row["spicerack_strategy"] = "[Removed for confidentiality — Internal revenue-cycle & contracting playbook.]"

    # 6. Redact rd_value_prop, target entities, next steps, and pharma portal URLs in Page 4 while preserving columns
    for part_row in demo["partnerships"]:
        if "BALANCE" in part_row["model"]:
            part_row["target_entity_type"] = "[Removed for confidentiality — Target Partner Entities]"
        part_row["rd_value_prop"] = "[Removed for confidentiality — Tailored clinical nutrition value proposition, reimbursement mechanics, and B2B partnership positioning for each model.]"
        part_row["next_step"] = "[Removed for confidentiality — Proprietary B2B outreach & contracting pipeline.]"
        part_row["portal_url"] = "[Removed for confidentiality — Direct Application / Partner Portal URL]"

    return demo

data = load_sanitized_data()

# --- HEADER & DAILY UPDATE BANNER ---
meta = data.get("system_metadata", {})
last_update = meta.get("last_automated_update", datetime.utcnow().strftime("%A, %B %d, %Y"))

st.title("RD Telehealth Policy Monitoring AI (Public Portfolio Demo)")
st.caption("Automated federal & state telehealth regulatory tracker, licensure map, and reimbursement intelligence engine.")

st.info(
    f"**Public Portfolio Edition:** Startup-specific strategic playbooks, internal unit-economics models, and B2B partner pipelines are redacted. "
    f"**Automated Daily Monitor Status:** Last verified on **{last_update}**."
)

tabs = st.tabs([
    "1. Policy Dashboard & Regulatory Summary",
    "2. 19-State Licensure Compact Map",
    "3. Billing & Reimbursement Reference",
    "4. CMMI Value-Based Models Overview",
    "5. Live Federal Register API Monitor",
    "6. Role-Based Alerting & Workflow (Preview)"
])

# --- TAB 1: POLICY TRACKER ---
with tabs[0]:
    st.subheader("Key Regulatory Deadlines & Sunsets")
    deadlines_df = pd.DataFrame(data["deadlines"])
    deadlines_df["days_remaining"] = deadlines_df["date"].apply(
        lambda d: (datetime.strptime(d, "%Y-%m-%d").date() - date.today()).days
    )
    st.dataframe(deadlines_df, use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("Policy Tracker & Direct Primary Sources")
    col_filter1, col_filter2 = st.columns(2)
    with col_filter1:
        score_filter = st.multiselect("Filter by Impact Score", ["High", "Medium", "Low"], default=["High", "Medium", "Low"])
    with col_filter2:
        search_filter = st.text_input("Search by tag or keyword (e.g., Obesity, Telehealth, G0669, CKM)")

    for pol in data["policies"]:
        if pol["impact_score"] not in score_filter:
            continue
        searchable_blob = (pol["impact_area"] + pol["name"] + pol["summary"]).lower()
        if search_filter and search_filter.lower() not in searchable_blob:
            continue

        with st.container(border=True):
            c1, c2, c3 = st.columns([3, 1.5, 1])
            c1.markdown(f"### {pol['name']}")
            c2.markdown(f"**Status:** `{pol['status']}`")
            c3.markdown(f"**Impact:** `{pol['impact_score']}`")

            st.markdown(f"**Tagged Areas:** `{pol['impact_area']}` | **Routed To:** `{pol['route_to']}`")
            st.markdown(f"**Policy Summary:** {pol['summary']}")
            st.warning(f"**Operational 'So What':** {pol['so_what']}")

            with st.expander("Strategic Playbook (Removed for confidentiality in Public Demo)"):
                for rec in pol["spicerack_recommendations"]:
                    st.markdown(f"- {rec}")

            col_p, col_s = st.columns(2)
            with col_p:
                st.markdown("**Direct Primary Sources:**")
                for link in pol["primary_links"]:
                    if link["url"] == "#confidential":
                        st.markdown(f"- {link['label']}")
                    else:
                        st.markdown(f"- [{link['label']}]({link['url']})")
            with col_s:
                st.markdown("**Direct Secondary & Reference Sources:**")
                for link in pol["secondary_links"]:
                    st.markdown(f"- [{link['label']}]({link['url']})")

# --- TAB 2: STATE LICENSURE MAP ---
with tabs[1]:
    st.subheader("Dietitian Licensure Compact (19 Member States) Map")
    st.markdown(
        "Tracks enacted Dietitian Licensure Compact states (2024–2026) ahead of expected 2027 privilege issuance, "
        "alongside non-compact state licensure postures. *(State compact status labels redacted for public demo.)*"
    )
    states_df = pd.DataFrame(data["states"])

    fig = px.choropleth(
        states_df,
        locations="state",
        locationmode="USA-states",
        color="_map_color_key",
        hover_name="state",
        hover_data={
            "_map_color_key": False,
            "reg_type": True,
            "privilege_active": True,
            "telehealth_notes": True
        },
        scope="usa",
        color_discrete_map={
            "Non-Compact (Home Base - No Bill Yet)": "#d62728",
            "Compact Enacted (2024)": "#1b7837",
            "Compact Enacted (2025)": "#5aae61",
            "Compact Enacted (2026)": "#a6dba0",
            "Low-Barrier Non-Compact": "#1f77b4"
        },
        title="Dietitian Licensure Compact Monitored Jurisdiction Footprint (Status Labels Redacted)"
    )
    # Hide legend so status labels are not revealed on the map
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, use_container_width=True)

    # Drop the internal color key column before rendering the public table
    display_states_df = states_df.drop(columns=["_map_color_key"])
    st.dataframe(display_states_df, use_container_width=True, hide_index=True)

# --- TAB 3: BILLING & CODING ---
with tabs[2]:
    st.subheader("Medicare Part B MNT Reimbursement Reference")
    st.markdown("Dietitians receive **85% of the Physician Fee Schedule** (42 C.F.R. § 414.64). Qualified beneficiaries have **$0 cost sharing**.")
    st.dataframe(pd.DataFrame(data["billing_codes_mnt"]), use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("CMS ACCESS Outcome-Aligned Payment (OAP) Codes")
    st.dataframe(pd.DataFrame(data["billing_codes_access"]), use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("Payer Coverage Architecture Comparison")
    st.dataframe(pd.DataFrame(data["payers"]), use_container_width=True, hide_index=True)

# --- TAB 4: CMMI MODELS ---
with tabs[3]:
    st.subheader("CMMI Value-Based Models (ACCESS, LEAD, BALANCE)")
    part_df = pd.DataFrame(data["partnerships"])
    st.dataframe(part_df, use_container_width=True, hide_index=True)

# --- TAB 5: LIVE FEDERAL REGISTER MONITOR ---
with tabs[4]:
    st.subheader("Live Federal Register API Query")
    st.caption("Queries the live public Federal Register API in real time for CMS rules and notices.")
    query_term = st.selectbox(
        "Select Policy Query",
        ["Medical Nutrition Therapy", "Physician Fee Schedule Telehealth", "Accountable Care"]
    )
    if st.button("Query Federal Register API Now"):
        results = fetch_federal_register_updates(query_term)
        for r in results:
            if "error" in r:
                st.error(r["error"])
            else:
                st.markdown(f"**[{r['title']}]({r['html_url']})** ({r['publication_date']} - *{r['type']}*)")
                st.caption(r["abstract"])

# --- TAB 6: READ-ONLY WORKFLOW PREVIEW ---
with tabs[5]:
    st.subheader("Role-Based Alert Routing & Audit Workflow (Read-Only Demo Preview)")
    st.markdown("In production, policy changes automatically trigger role-specific Slack webhooks and log compliance audit tasks:")
    sample_tasks = pd.DataFrame([
        {"Policy": "Medicare Telehealth Policy (CAA 2026)", "Impact Area": "Origination Site Compliance", "Routed Role": "Compliance", "Sample Action": "Verify patient physical location capture in telehealth intake forms."},
        {"Policy": "CMS ACCESS Model", "Impact Area": "Reimbursement & Coding", "Routed Role": "Revenue Cycle", "Sample Action": "Configure G0669 & G0671 billing rules and 20% coinsurance tracking."},
        {"Policy": "CMS LEAD Model", "Impact Area": "Value-Based Contracting", "Routed Role": "Business Development", "Sample Action": "Monitor CMMI ACO participant list releases for preventive nutrition partnerships."}
    ])
    st.dataframe(sample_tasks, use_container_width=True, hide_index=True)
