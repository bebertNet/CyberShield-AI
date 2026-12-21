"""CyberShield AI local Streamlit deployment demo. Launch from project root."""
from pathlib import Path
from time import perf_counter
import json

import numpy as np
import pandas as pd
import streamlit as st

from src.inference import (MODEL_REL, TEST_REL, MAX_BYTES, RAW, load_model,
                           read_batch, score_batch, classify, evaluate)
from src.monitoring import summarize

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="CyberShield AI", page_icon="🛡️", layout="wide")
st.title("CyberShield AI")
st.caption("Network traffic anomaly detection • Offline research prototype • Human review only")
st.info("Analyze authorized UNSW-NB15-format CSV records. No live network monitoring or automatic traffic blocking.")

@st.cache_resource(show_spinner=False)
def cached_model(path_marker):
    # Marker includes file size and modification time so local model replacement reloads it.
    return load_model(ROOT)

path = ROOT / MODEL_REL
if not path.is_file():
    st.error(f"Local model missing: {MODEL_REL}. Run notebook 04 in your project first.")
    st.stop()
try:
    bundle, meta = cached_model((path.stat().st_size, path.stat().st_mtime_ns))
except Exception as exc:
    st.error(f"Unable to load the trusted Step 4 model: {type(exc).__name__}: {exc}")
    st.stop()

with st.sidebar:
    st.header("Detection settings")
    st.caption("Model: XGBoost • 42 raw features")
    st.metric("Saved threshold", f"{meta['threshold']:.6f}")
    selected = st.radio("Threshold mode", ["Saved validation threshold", "Custom simulation"])
    threshold = (meta["threshold"] if selected == "Saved validation threshold"
                 else st.slider("Score cutoff", 0.0, 1.0, float(round(meta["threshold"], 3)), .001,
                                help="Simulation only; no test-set threshold tuning for the research benchmark."))
    st.caption("An alert means score ≥ cutoff, not a verified incident.")
    st.divider()
    source = st.radio("Input source", ["Local official test dataset", "Upload authorized CSV"])
    data = None
    if source == "Upload authorized CSV":
        up = st.file_uploader("UNSW-NB15-format CSV", type="csv")
        if up is not None:
            if up.size > MAX_BYTES:
                st.error("Max upload size: 64 MiB.")
            else:
                data = up.getvalue()
    else:
        local = ROOT / TEST_REL
        if not local.is_file():
            st.warning(f"Place your authorized dataset at {TEST_REL}.")
        elif local.stat().st_size > MAX_BYTES:
            st.error("Local file exceeds the 64 MiB demo limit.")
        else:
            data = local.read_bytes()
            st.caption("Uses the full official test CSV (up to 100,000 rows).")
    st.caption("No uploaded records or predictions are saved by this app.")
    run = st.button("Analyze traffic", type="primary", width="stretch", disabled=data is None)

# Clear state when source or input changes; no cross-batch score mixing.
# Keep only scores, labels (if supplied), and aggregate quality in this session.
import hashlib
batch_key = hashlib.sha256(data).hexdigest() if data else None
state_key = (batch_key, meta["artifact_sha256"])
if st.session_state.get("batch_key") != state_key:
    st.session_state.pop("result", None)
    st.session_state["batch_key"] = state_key
if run:
    st.session_state.pop("result", None)
    try:
        with st.spinner("Validating and scoring records…"):
            frame = read_batch(data)
            start = perf_counter()
            scores, quality = score_batch(frame, bundle)
            elapsed = perf_counter()-start
            labels = frame[["label"]].copy() if "label" in frame else pd.DataFrame(index=range(len(frame)))
        st.session_state["result"] = (scores, quality, labels, elapsed)
    except Exception as exc:
        st.error(f"Analysis failed: {type(exc).__name__}: {exc}")

result = st.session_state.get("result")
if result is not None:
    scores, quality, labels, elapsed = result
    pred = classify(scores, threshold)
    ev = evaluate(labels, scores, threshold)
    summary = summarize(scores, threshold, quality, meta, ev, elapsed)
    st.subheader("Batch overview")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Analyzed flows", f"{len(scores):,}")
    c2.metric("Predicted normal", f"{int((pred == 0).sum()):,}")
    c3.metric("Predicted anomalous", f"{int(pred.sum()):,}")
    c4.metric("Alert rate", f"{pred.mean():.2%}")
    st.caption(f"Cutoff: {threshold:.6f} • Scoring time: {elapsed:.2f} s • Scores are not calibrated probabilities.")
    tab1, tab2, tab3 = st.tabs(["Detection results", "Threshold & evaluation", "Monitoring & provenance"])
    with tab1:
        left, right = st.columns([1, 2])
        with left:
            st.subheader("Prediction totals")
            st.bar_chart(pd.DataFrame({"Flows":[int((pred==0).sum()),int(pred.sum())]},
                                       index=["Normal","Anomalous"]), color="#167D8D")
        with right:
            st.subheader("Model score distribution")
            counts, edges = np.histogram(scores, bins=np.linspace(0, 1, 11))
            st.bar_chart(pd.DataFrame({"Flows":counts}, index=[f"{x:.1f}–{y:.1f}" for x,y in zip(edges[:-1],edges[1:])]), color="#2876AA")
        st.subheader("Sample alert queue (up to 100 flagged rows)")
        ix = np.flatnonzero(pred == 1)
        ix = ix[np.argsort(-scores[ix])][:100]
        st.dataframe(pd.DataFrame({"CSV row (1-based, excluding header)": ix+1,
                                   "Model score":scores[ix], "Status":"Review required"}),
                     hide_index=True, width="stretch")
        st.caption("Row references are local to this batch. A score does not establish malicious intent.")
    with tab2:
        st.subheader("Cutoff comparison on this batch")
        cutoffs = sorted(set([meta["threshold"], threshold, .9, .5]))
        rows = []
        for t in cutoffs:
            p = classify(scores,t)
            e = evaluate(labels,scores,t)
            rows.append({"Cutoff":t,"Alerts":int(p.sum()),"Alert rate": float(p.mean()),
                         "Recall":e.get("recall") if e and e.get("valid") else None,
                         "False-positive rate":e.get("fpr") if e and e.get("valid") else None})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                     column_config={"Cutoff":st.column_config.NumberColumn(format="%.6f"),
                                    "Alert rate":st.column_config.NumberColumn(format="percent"),
                                    "Recall":st.column_config.NumberColumn(format="percent"),
                                    "False-positive rate":st.column_config.NumberColumn(format="percent")})
        st.caption("Custom cutoffs are demonstrations only. The saved threshold was selected on validation data.")
        if ev and ev.get("valid"):
            st.subheader("Retrospective evaluation — supplied labels")
            def pct(x):
                return "N/A" if x is None else f"{x:.2%}"
            cols=st.columns(4)
            for col, key, name in zip(cols,["accuracy","precision","recall","fpr"],["Accuracy","Precision","Recall","False-positive rate"]):
                col.metric(name,pct(ev[key]))
            st.dataframe(pd.DataFrame([[ev["tn"],ev["fp"]],[ev["fn"],ev["tp"]]],
                         index=["Actual normal","Actual anomaly"],columns=["Predicted normal","Predicted anomaly"]),
                         width="stretch")
            st.caption("Labels never enter the model. This is batch evaluation, not production performance.")
        else:
            st.warning(ev.get("reason") if ev else "No ground-truth label column: recall, precision and false-positive rate cannot be measured.")
    with tab3:
        st.subheader("Input quality checks")
        q1,q2,q3=st.columns(3)
        q1.metric("Missing / non-finite cells",quality["missing_or_nonfinite_cells"])
        q2.metric("Rows with missing features",quality["rows_with_missing_features"])
        q3.metric("Duplicate predictor rows",quality["duplicate_predictor_rows"])
        st.write("Unseen category counts (handled by fitted encoder):",quality["unknown_category_cells"])
        st.write(f"Ignored columns: {quality['ignored_column_count']} (including labels and IDs when present).")
        st.subheader("Model provenance")
        st.code(meta["artifact_sha256"],language=None)
        st.json(meta["versions"],expanded=False)
        st.download_button("Download aggregate monitoring snapshot",
                           data=json.dumps(summary,indent=2,allow_nan=False),
                           file_name="cybershield_monitoring.json",mime="application/json",
                           help="Contains counts, thresholds, metrics, runtime versions and artifact hash; no raw records.")
        st.caption("Monitoring checks are simple quality and score indicators, not statistical drift detection or automatic retraining.")
else:
    st.subheader("Start a batch analysis")
    st.write("Select the local official test set or upload an authorized CSV, then choose Analyze traffic.")
    st.caption("Required fields must match the 42 raw features used in notebook 04. Extra columns are ignored.")
    with st.expander("Required input schema"):
        st.code(", ".join(RAW),language=None)

st.divider()
st.subheader("Archived research evidence")
st.caption("Reference benchmark from the original research run, not the current batch or local model.")
bench=ROOT/"reports"/"benchmark"
a,b=st.columns(2)
for col, name, label in [(a,"04_model_comparison.png","Original model comparison"),
                         (b,"02_shap_importance.png","Original global SHAP feature importance")]:
    with col:
        if (bench/name).is_file():
            st.image(str(bench/name),caption=label,width="stretch")
        else:
            st.caption(f"{label} not available locally.")
st.caption("Reference charts do not explain individual predictions. See the Step 5 audit for fairness and TTL sensitivity limitations.")
