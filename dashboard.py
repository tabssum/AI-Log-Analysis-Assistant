import requests
import streamlit as st

st.set_page_config(page_title="Log Intelligence | Incident Operations", page_icon="🔎", layout="wide")

API_URL = "http://127.0.0.1:8000"

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
html, body, [class*="css"] {font-family:'DM Sans',sans-serif;}
.stApp {background:#0b1120;color:#e5edf8;}
[data-testid="stHeader"] {background:rgba(11,17,32,.92);}
[data-testid="stSidebar"] {background:#101a2d;border-right:1px solid #24334d;}
[data-testid="stSidebar"] * {color:#dbe7f7;}
.brand {font-family:'Space Grotesk',sans-serif;font-size:1.25rem;font-weight:700;color:#f8fbff;}
.brand-sub {color:#8fa4c2;font-size:.72rem;letter-spacing:1.4px;text-transform:uppercase;}
.hero {background:linear-gradient(115deg,#142746,#172f50 55%,#173d50);border:1px solid #29496c;border-radius:18px;padding:25px 28px;margin:8px 0 22px;}
.kicker,.section-label {color:#70d6d0;font-size:.72rem;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;}
.hero-title {color:white;font-family:'Space Grotesk',sans-serif;font-size:1.85rem;font-weight:700;margin:7px 0;}
.hero-copy,.muted {color:#b9cce2;font-size:.9rem;}
.status-pill {display:inline-block;background:#123b36;color:#78e0c2;border:1px solid #22685c;border-radius:20px;padding:5px 11px;font-size:.75rem;font-weight:700;}
div[data-testid="stMetric"] {background:#121f34;border:1px solid #263a57;border-radius:14px;padding:16px 18px;}
div[data-testid="stMetricLabel"] {color:#9fb2cc;}
div[data-testid="stMetricValue"] {color:#f4f8ff;font-family:'Space Grotesk',sans-serif;}
.stButton>button,.stFormSubmitButton>button {border-radius:10px;border:1px solid #3478b9;background:linear-gradient(90deg,#1768a8,#168b91);color:white;font-weight:700;min-height:2.7rem;}
.stButton>button:hover,.stFormSubmitButton>button:hover {border-color:#6bcacb;color:white;}
.stTextInput input,.stTextArea textarea {background:#111e32;border-color:#304765;color:#eef5ff;border-radius:9px;}
div[data-testid="stExpander"] {background:#111e32;border:1px solid #293d59;border-radius:12px;}
hr {border-color:#263750;}
</style>
""", unsafe_allow_html=True)


def get_all_incidents():
    response = requests.get(f"{API_URL}/incidents", timeout=15)
    response.raise_for_status()
    return response.json()


def get_incident_details(incident_id):
    response = requests.get(f"{API_URL}/incidents/{incident_id}", timeout=15)
    response.raise_for_status()
    return response.json()


def submit_incident(payload):
    response = requests.post(f"{API_URL}/investigate", json=payload, timeout=300)
    response.raise_for_status()
    return response.json()


def api_error(exc, action):
    st.error(f"Unable to {action}.")
    if getattr(exc, "response", None) is not None:
        st.caption(f"API status: {exc.response.status_code}")
        try:
            st.json(exc.response.json())
        except ValueError:
            st.code(exc.response.text)
    else:
        st.caption(str(exc))
        st.info("Check that FastAPI is running at http://127.0.0.1:8000.")


def hero(kicker, title, description):
    st.markdown(f"""
    <div class="hero">
      <div class="kicker">{kicker}</div>
      <div class="hero-title">{title}</div>
      <p class="hero-copy">{description}</p>
      <span class="status-pill">● Workspace ready</span>
    </div>""", unsafe_allow_html=True)


def show_result(result):
    st.success("Investigation completed and saved.")
    a, b, c = st.columns(3)
    a.metric("Status", result.get("status", "Completed"))
    b.metric("Root cause", result.get("root_cause") or "Undetermined")
    c.metric("Confidence", result.get("confidence_level") or "Unknown")

    with st.expander("📄 Full investigation report", expanded=True):
        st.markdown(result.get("investigation_report") or "No report available.")
    with st.expander("🛠️ Recommended actions", expanded=True):
        recommendations = result.get("recommendations") or []
        if recommendations:
            for i, item in enumerate(recommendations, 1):
                st.markdown(f"**{i}.** {item}")
        else:
            st.info("No recommendations available.")
    with st.expander("🕒 Incident timeline"):
        timeline = result.get("incident_timeline") or []
        if timeline:
            st.dataframe(timeline, use_container_width=True, hide_index=True)
        else:
            st.info("No timeline events available.")
    with st.expander("✓ Investigation validation"):
        st.json(result.get("validation_result") or {})
    st.caption(f"Incident ID: {result.get('incident_id', 'Not supplied')}")


with st.sidebar:
    st.markdown('<div class="brand">🔎 LOG INTELLIGENCE</div>', unsafe_allow_html=True)
    st.markdown('<div class="brand-sub">Incident operations center</div>', unsafe_allow_html=True)
    st.divider()
    page = st.radio("WORKSPACE", ["Dashboard", "Investigate Incident", "Incident History"])
    st.divider()
    st.markdown("**Platform components**")
    st.caption("FastAPI · LangGraph · ChromaDB")
    st.caption("PostgreSQL · Streamlit")
    st.markdown('<span class="status-pill">● Local API configured</span>', unsafe_allow_html=True)
    st.caption("127.0.0.1:8000")


if page == "Dashboard":
    hero("Operations overview", "AI-Powered Log Intelligence",
         "Monitor incidents, investigate service failures and review evidence from one workspace.")
    try:
        incidents = get_all_incidents()
        total = len(incidents)
        critical = sum(1 for x in incidents if (x.get("severity") or "").upper() == "CRITICAL")
        unresolved = sum(1 for x in incidents if not x.get("root_cause") or str(x.get("root_cause")).lower() == "undetermined")
        services = len({x.get("service") for x in incidents if x.get("service")})

        st.markdown('<div class="section-label">LIVE INCIDENT METRICS</div>', unsafe_allow_html=True)
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total incidents", total)
        c2.metric("Critical incidents", critical)
        c3.metric("Pending root cause", unresolved)
        c4.metric("Services affected", services)

        st.markdown('<div class="section-label">RECENT ACTIVITY</div>', unsafe_allow_html=True)
        if incidents:
            st.dataframe(incidents[:8], use_container_width=True, hide_index=True)
        else:
            st.info("No incidents have been recorded yet. Start by investigating an incident.")

        st.markdown('<div class="section-label">INVESTIGATION WORKFLOW</div>', unsafe_allow_html=True)
        w1, w2, w3, w4 = st.columns(4)
        w1.markdown("**01 · Ingest**  \nNormalize application logs")
        w2.markdown("**02 · Retrieve**  \nFind relevant log evidence")
        w3.markdown("**03 · Investigate**  \nAnalyze events and timeline")
        w4.markdown("**04 · Persist**  \nSave reports to PostgreSQL")
    except requests.exceptions.RequestException as exc:
        api_error(exc, "load dashboard data")


elif page == "Investigate Incident":
    hero("Investigation workspace", "Investigate an incident",
         "Provide incident metadata and application logs to run the investigation workflow.")

    with st.form("incident_form", clear_on_submit=False):
        st.markdown("#### Incident details")
        left, right = st.columns(2)
        with left:
            incident_id = st.text_input("Incident ID", placeholder="INC-003")
            source_id = st.text_input(
                "Source ID", placeholder="manual-INC-003",
                help="Use the ChromaDB source ID when querying indexed logs. A unique ID is acceptable for logs not previously indexed."
            )
            service = st.text_input("Service name", placeholder="payment-service")
            severity = st.selectbox("Reported severity", ["LOW", "MEDIUM", "HIGH", "CRITICAL"])
        with right:
            title = st.text_input("Incident title", placeholder="Payment service unavailable")
            start_time = st.text_input("Start time", placeholder="2026-12-05T10:00:00")
            end_time = st.text_input("End time", placeholder="2026-12-05T10:10:00")

        st.divider()
        st.markdown("#### Application log evidence")
        log_contents = st.text_area(
            "Paste application logs", height=260,
            placeholder=("2026-12-05 10:00:00 INFO payment-service started\n"
                         "2026-12-05 10:01:00 INFO payment-service processing payment\n"
                         "2026-12-05 10:02:00 ERROR payment-service request failed\n"
                         "2026-12-05 10:03:00 CRITICAL payment-service service unavailable")
        )
        submitted = st.form_submit_button("▶  Run incident investigation", type="primary", use_container_width=True)

    if submitted:
        required = {
            "Incident ID": incident_id, "Source ID": source_id, "Service name": service,
            "Incident title": title, "Start time": start_time, "End time": end_time,
            "Application logs": log_contents,
        }
        missing = [name for name, value in required.items() if not value or not value.strip()]
        if missing:
            st.error("Please complete: " + ", ".join(missing))
        else:
            payload = {
                "incident_id": incident_id.strip(), "source_id": source_id.strip(),
                "service": service.strip(), "severity": severity, "title": title.strip(),
                "start_time": start_time.strip(), "end_time": end_time.strip(),
                "log_contents": log_contents.strip(),
            }
            try:
                with st.spinner("Analyzing logs, retrieving evidence and building the incident report..."):
                    result = submit_incident(payload)
                show_result(result)
            except requests.exceptions.HTTPError as exc:
                api_error(exc, "submit the investigation")
            except requests.exceptions.RequestException as exc:
                api_error(exc, "connect to the investigation API")
            except Exception as exc:
                st.error(f"Unexpected error: {exc}")


elif page == "Incident History":
    hero("Incident records", "Incident history",
         "Browse saved incidents and open their investigation reports.")
    try:
        incidents = get_all_incidents()
        if not incidents:
            st.info("No incidents found in the database.")
        else:
            st.markdown('<div class="section-label">SAVED INCIDENTS</div>', unsafe_allow_html=True)
            st.dataframe(incidents, use_container_width=True, hide_index=True)
            st.markdown('<div class="section-label">INCIDENT DETAILS</div>', unsafe_allow_html=True)
            incident_ids = [x["incident_id"] for x in incidents]
            selected_id = st.selectbox("Choose an incident", incident_ids)
            if st.button("View investigation report", type="primary"):
                details = get_incident_details(selected_id)
                st.divider()
                st.subheader(details.get("title") or selected_id)
                x, y, z = st.columns(3)
                x.metric("Incident ID", details.get("incident_id", selected_id))
                y.metric("Root cause", details.get("root_cause") or "Undetermined")
                z.metric("Confidence", details.get("confidence_level") or "Unknown")
                st.markdown(f"**Reported severity:** `{details.get('severity', 'Unknown')}`")
                with st.expander("📄 Full investigation report", expanded=True):
                    st.markdown(details.get("investigation_report") or "No report available.")
                with st.expander("🛠️ Recommendations", expanded=True):
                    recommendations = details.get("recommendations") or []
                    if recommendations:
                        for i, item in enumerate(recommendations, 1):
                            st.markdown(f"**{i}.** {item}")
                    else:
                        st.info("No recommendations available.")
                with st.expander("✓ Validation result"):
                    st.json(details.get("validation_result") or {})
                with st.expander("Incident metadata"):
                    st.json({
                        "service": details.get("service"),
                        "start_time": details.get("start_time"),
                        "end_time": details.get("end_time"),
                        "created_at": details.get("created_at"),
                    })
    except requests.exceptions.RequestException as exc:
        api_error(exc, "retrieve incident history")
    except Exception as exc:
        st.error(f"Unexpected error: {exc}")
