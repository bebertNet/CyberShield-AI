"""CyberShield AI Streamlit client for the local FastAPI backend."""
import json

import httpx
import pandas as pd
import streamlit as st

API = "http://127.0.0.1:8000"
st.set_page_config(page_title="CyberShield AI | Deployment", page_icon="🛡️", layout="wide")
st.title("CyberShield AI")
st.caption("Network traffic anomaly detection • FastAPI deployment • Offline research")
st.info("Human review only. The model scores authorized offline CSV records; it does not monitor or block live traffic.")


def call(method, endpoint, **kwargs):
    try:
        r = httpx.request(method, API + endpoint, timeout=90.0, trust_env=False, **kwargs)
        r.raise_for_status()
        return r.json()
    except httpx.HTTPStatusError as exc:
        try:
            detail = exc.response.json().get("detail", "Request failed.")
        except ValueError:
            detail = "Request failed."
        raise RuntimeError(f"HTTP {exc.response.status_code}: {detail}") from exc
    except httpx.HTTPError as exc:
        raise RuntimeError("Local API unavailable. Start: python -m uvicorn api:app --host 127.0.0.1 --port 8000") from exc


try:
    meta = call("GET", "/v1/model")
except RuntimeError as exc:
    st.error(str(exc))
    st.stop()

with st.sidebar:
    st.success("FastAPI service connected")
    st.link_button("Open API documentation", API + "/docs")
    st.divider()
    st.header("Model configuration")
    st.metric("Saved validation cutoff", f"{meta['threshold']:.6f}")
    choices = ["Configured default", "Saved validation threshold"]
    if meta["allow_threshold_simulation"]:
        choices.append("Custom simulation")
    selected = st.radio("Threshold mode", choices)
    if selected == "Configured default":
        threshold = None
    elif selected == "Saved validation threshold":
        threshold = meta["threshold"]
    else:
        threshold = st.slider("Cutoff", 0., 1., float(round(meta["threshold"], 3)), .001)
    st.caption("Custom settings are simulations, not newly validated thresholds.")
    source = st.radio("Input source", ["Local official test dataset", "Upload authorized CSV"])
    upload = None
    available = meta["local_test_enabled"] and meta["local_test_available"]
    if source == "Local official test dataset":
        if not available:
            st.warning("Authorized official test dataset missing from the API server.")
        ready = available
    else:
        upload = st.file_uploader("Authorized UTF-8 CSV", type="csv")
        ready = upload is not None and 0 < upload.size <= meta["max_upload_bytes"]
        if upload is not None and upload.size > meta["max_upload_bytes"]:
            st.error("File exceeds service upload limit.")
    analyze = st.button("Analyze traffic", type="primary", width="stretch", disabled=not ready)
    st.caption(f"Limit: {meta['max_rows']:,} records; {meta['max_upload_bytes'] // 1048576} MiB.")

if analyze:
    st.session_state.pop("api_result", None)
    params = {} if threshold is None else {"threshold": threshold}
    try:
        with st.spinner("FastAPI is validating and scoring the batch…"):
            if source == "Local official test dataset":
                result = call("POST", "/v1/predict/local", params=params)
            else:
                result = call("POST", "/v1/predict/csv", params=params,
                              content=upload.getvalue(), headers={"Content-Type": "text/csv"})
            st.session_state["api_result"] = result
    except RuntimeError as exc:
        st.error(str(exc))

result = st.session_state.get("api_result")
if result is not None:
    r = result["run"]
    st.subheader("Last completed API run")
    st.caption(f"Run {r['run_id'][:12]} · {r['source']} · cutoff {r['applied_threshold']:.6f}. "
               "Change settings and click Analyze traffic to record a new experiment.")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Analyzed flows", f"{r['records']:,}")
    c2.metric("Predicted normal", f"{r['predicted_normal']:,}")
    c3.metric("Predicted anomalous", f"{r['predicted_anomalous']:,}")
    c4.metric("Alert rate", f"{r['alert_rate']:.2%}")
    tabs = st.tabs(["Detection results", "Threshold & evaluation", "Monitoring & provenance"])
    with tabs[0]:
        left,right = st.columns([1,2])
        with left:
            st.subheader("Prediction totals")
            st.bar_chart(pd.DataFrame({"Flows":[r["predicted_normal"], r["predicted_anomalous"]]},
                                      index=["Normal", "Anomalous"]), color="#167D8D")
        with right:
            st.subheader("Score distribution")
            st.bar_chart(pd.DataFrame(result["score_histogram"]).set_index("score_band"), color="#2876AA")
        st.caption("Scores are not calibrated probabilities; flagged flows require review.")
    with tabs[1]:
        st.subheader("Threshold comparison")
        table = pd.DataFrame(result["cutoff_comparison"])
        st.dataframe(table, hide_index=True, width="stretch",
                     column_config={k: st.column_config.NumberColumn(format="percent")
                                    for k in ["alert_rate","recall","fpr"]})
        st.caption("Comparison values are simulations on this same batch. Only the applied threshold is logged as its own run.")
        ev = r["evaluation"]
        if ev and ev.get("valid"):
            cols = st.columns(4)
            for col,k,title in zip(cols,["accuracy","precision","recall","fpr"],
                                   ["Accuracy","Precision","Recall","False-positive rate"]):
                col.metric(title,"N/A" if ev[k] is None else f"{ev[k]:.2%}")
            st.dataframe(pd.DataFrame([[ev["tn"],ev["fp"]],[ev["fn"],ev["tp"]]],
                         index=["Actual normal","Actual anomaly"], columns=["Predicted normal","Predicted anomaly"]),
                         width="stretch")
        else:
            st.warning(ev.get("reason") if ev else "No valid binary label: supervised performance unavailable.")
    with tabs[2]:
        q = r["input_quality"]
        a,b,c = st.columns(3)
        a.metric("Rows with missing inputs", q["rows_with_missing_features"])
        b.metric("Duplicate predictor rows", q["duplicate_predictor_rows"])
        c.metric("Scoring time", f"{r['inference_seconds']:.2f}s")
        st.write("Unknown category counts",q["unknown_category_cells"])
        st.write("Model SHA-256")
        st.code(r["artifact_sha256"], language=None)
        st.write("Configuration SHA-256")
        st.code(r["config_sha256"], language=None)
        st.json(r["versions"], expanded=False)
        st.download_button("Download aggregate run", data=json.dumps(r, indent=2),
                           file_name="cybershield_run_summary.json", mime="application/json")
else:
    st.subheader("Analyze an authorized batch")
    st.write("Select the official test dataset or upload a compatible CSV and click Analyze traffic. The backend loads the trusted Step 4 transformer and model.")
st.divider()
st.subheader("Local experiment history")
st.caption("Successful runs in SQLite: configuration, model fingerprint, cutoff, counters and aggregate metrics. No raw features or per-record predictions.")
try:
    runs=call("GET", "/v1/runs", params={"limit":30})["runs"]
    if runs:
        rows=[]
        for item in runs:
            ev=item.get("evaluation") or {}
            rows.append({"Run ID":item["run_id"][:12],"UTC":item["generated_utc"],
                         "Cutoff":item["applied_threshold"],"Mode":item["threshold_mode"],
                         "Records":item["records"],"Alerts":item["predicted_anomalous"],
                         "Recall":ev.get("recall"),"FPR":ev.get("fpr"),
                         "Model SHA":item["artifact_sha256"][:12],
                         "Config SHA":item["config_sha256"][:12]})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                     column_config={k:st.column_config.NumberColumn(format="percent") for k in ["Recall","FPR"]})
    else:
        st.caption("No successful experiments yet.")
except RuntimeError as exc:
    st.warning(str(exc))
