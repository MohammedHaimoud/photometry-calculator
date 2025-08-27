import io
import math
from statistics import median
from flask import Flask, request, send_file, render_template_string, flash, redirect, url_for
import pandas as pd
import numpy as np

app = Flask(__name__)
app.secret_key = "replace-this-with-a-random-secret"

ASTRO_HTML = r"""
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Astro Photometry & Color Index Calculator</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <!-- Astronomy themed icons (FontAwesome) -->
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css"/>
    <style>
      body {
        min-height: 100vh;
        background: linear-gradient(120deg, #090f30 0%, #191c49 100%);
        position: relative;
        overflow-x: hidden;
      }
      .starfield {
        pointer-events: none;
        position: fixed;
        top: 0; left: 0; width: 100vw; height: 100vh; z-index: 0;
        background: transparent;
      }
      .star {
        position: absolute;
        border-radius: 50%;
        background: white;
        opacity: .7;
        animation: twinkle 4s infinite;
      }
      @keyframes twinkle {
        0%,100% { opacity: .7; }
        50% { opacity: 1; }
      }
      .glass-card {
        background: rgba(25, 28, 73, 0.88);
        backdrop-filter: blur(3px);
        border-radius: 24px;
        box-shadow: 0 0 32px 0 rgba(80, 110, 200, 0.18), 0 0 0 2px #6f7edb44 inset;
        border: 1.5px solid #6f7edb55;
        margin: 40px 0;
        z-index: 2;
      }
      .gradient-header {
        background: linear-gradient(90deg, #2e328f 0%, #7b52c3 50%, #ffbc42 100%);
        color: #fff;
        border-radius: 24px 24px 0 0;
        padding: 2rem 0 1rem 0;
        box-shadow: 0 0 16px 0 #ffbc4260;
      }
      .astro-title {
        font-family: 'Orbitron', 'Segoe UI', sans-serif;
        font-weight: 700;
        letter-spacing: .04em;
        font-size: 2.25rem;
        color: #ffbc42;
        text-shadow: 0 0 8px #6f7edb, 0 0 2px #fff;
      }
      .astro-subtitle {
        color: #e4ddff;
        font-size: 1.15rem;
        font-weight: 400;
        text-shadow: 0 0 2px #fff;
      }
      .astro-icon {
        color: #ffbc42;
        font-size: 2.1rem;
        vertical-align: middle;
        margin-right: .5rem;
        text-shadow: 0 0 7px #ffbc42aa;
      }
      label.form-label { font-weight: 500; color: #e4ddff; }
      .form-control, .form-check-input {
        background: rgba(255,255,255,0.08);
        border-radius: 8px;
        border-color: #6f7edb55;
        color: #1d2245;
        font-weight: 500;
      }
      .form-control:focus { border-color: #ffbc42; box-shadow: 0 0 0 2px #ffbc4260; }
      .form-check-input:checked { background-color: #ffbc42; border-color: #ffbc42; }
      .btn-astro {
        background: linear-gradient(90deg, #2e328f 0%, #7b52c3 80%, #ffbc42 100%);
        color: #fff; font-weight: 700; border: none; font-size: 1.2rem;
        box-shadow: 0 0 16px #7b52c360;
        border-radius: 12px;
        transition: box-shadow .15s;
      }
      .btn-astro:hover, .btn-astro:focus { box-shadow: 0 0 32px #ffbc4280; color: #fff; }
      .section-title { font-size: 1.25rem; color: #ffbc42; font-weight: 700; margin-bottom: 6px; }
      .section-subtitle { color: #e4ddff; font-size: .99rem; margin-bottom: 6px; }
      .footer { opacity: 0.87; color: #e4ddff; margin-top: 40px; font-size: .98em; }
      .astro-formula { font-family: 'IBM Plex Mono', monospace; background: #191c49; color: #ffbc42; border-radius: 8px; padding: 2px 8px; display: inline-block; }
      .alert-warning, .alert-danger, .alert-success {
        border-radius: 12px;
        font-size: 1.05em;
        font-weight: 500;
      }
      .astro-options {
        background: rgba(44, 53, 90, 0.7);
        border-radius: 16px;
        padding: 18px 18px 8px 18px;
        margin-bottom: 24px;
        box-shadow: 0 0 24px #191c4930;
      }
      .astro-options .form-check-label {
        color: #f7f7fa;
        text-shadow: 0 1px 8px #2e328f80;
        font-weight: 500;
        font-size: 1.07em;
        letter-spacing: 0.01em;
      }
      @media (max-width: 780px) {
        .glass-card { margin: 10px 0; }
        .gradient-header { padding: 1.1rem 0 .6rem 0;}
        .astro-title { font-size: 1.5rem; }
      }
    </style>
    <link href="https://fonts.googleapis.com/css?family=Orbitron:700&display=swap" rel="stylesheet">
    <link href="https://fonts.googleapis.com/css?family=IBM+Plex+Mono:400&display=swap" rel="stylesheet">
  </head>
  <body>
    <div class="starfield" aria-hidden="true"></div>
    <div class="container py-4">
      <div class="gradient-header text-center mb-4 shadow-sm">
        <span class="astro-icon"><i class="fa-solid fa-star-and-crescent"></i></span>
        <span class="astro-title">Astro Photometry & Color Index Calculator</span>
        <p class="astro-subtitle mt-2"><i class="fa-solid fa-telescope"></i> Upload B & V filter star lists, reference stars, and get calibrated magnitudes & the B–V color index for distance estimation.</p>
      </div>

      {% with messages = get_flashed_messages(with_categories=true) %}
        {% if messages %}
          {% for category, message in messages %}
            <div class="alert alert-{{category}} mt-3">{{message}}</div>
          {% endfor %}
        {% endif %}
      {% endwith %}

      <div class="row justify-content-center">
        <div class="col-xl-9 col-lg-10">
          <div class="glass-card shadow-sm">
            <div class="card-body px-4 py-4">
              <form method="POST" enctype="multipart/form-data" action="{{ url_for('process') }}">
                <div class="row g-4">
                  <div class="col-12">
                    <label class="form-label"><i class="fa-solid fa-circle-info text-info"></i> Session Info (optional)</label>
                    <input type="text" class="form-control" name="image_info" placeholder="e.g., M13, 2025-08-26">
                  </div>
                  <div class="col-md-6">
                    <label class="form-label required"><i class="fa-solid fa-filter text-primary"></i> Exposure Time (sec) for <b>B</b> filter</label>
                    <input type="number" step="any" min="0" class="form-control" name="exptime_B" required>
                  </div>
                  <div class="col-md-6">
                    <label class="form-label required"><i class="fa-solid fa-filter text-success"></i> Exposure Time (sec) for <b>V</b> filter</label>
                    <input type="number" step="any" min="0" class="form-control" name="exptime_V" required>
                  </div>
                </div>

                <div class="row mt-4">
                  <div class="col-12">
                    <div class="section-title"><i class="fa-solid fa-star text-warning"></i> Reference Stars <span class="small text-muted">(up to 3 for each filter)</span></div>
                    <div class="section-subtitle">Provide Intensity and Real Magnitude for each filter separately. Use the same order for B and V. <span class="text-info">Both fields required for calibration.</span></div>
                  </div>
                </div>
                <div class="row">
                  <div class="col-md-6">
                    <div class="section-title text-primary"><i class="fa-solid fa-circle text-primary"></i> B Filter References</div>
                    {% for i in [1,2,3] %}
                    <div class="row mb-2 ref-border rounded px-2 py-2 mx-1">
                      <div class="col-md-4 mb-2 mb-md-0">
                        <label class="form-label">Ref {{i}} Name/ID</label>
                        <input type="text" class="form-control" name="refB{{i}}_name" placeholder="e.g., APASS 12345">
                      </div>
                      <div class="col-md-4 mb-2 mb-md-0">
                        <label class="form-label required">Intensity (B)</label>
                        <input type="number" step="any" min="0" class="form-control" name="refB{{i}}_intensity" placeholder="counts">
                      </div>
                      <div class="col-md-4 mb-2 mb-md-0">
                        <label class="form-label required">Real Mag (B, catalog)</label>
                        <input type="number" step="any" class="form-control" name="refB{{i}}_mreal" placeholder="e.g., 12.345">
                      </div>
                    </div>
                    {% endfor %}
                  </div>
                  <div class="col-md-6">
                    <div class="section-title text-success"><i class="fa-solid fa-circle text-success"></i> V Filter References</div>
                    {% for i in [1,2,3] %}
                    <div class="row mb-2 ref-border rounded px-2 py-2 mx-1">
                      <div class="col-md-4 mb-2 mb-md-0">
                        <label class="form-label">Ref {{i}} Name/ID</label>
                        <input type="text" class="form-control" name="refV{{i}}_name" placeholder="e.g., APASS 12345">
                      </div>
                      <div class="col-md-4 mb-2 mb-md-0">
                        <label class="form-label required">Intensity (V)</label>
                        <input type="number" step="any" min="0" class="form-control" name="refV{{i}}_intensity" placeholder="counts">
                      </div>
                      <div class="col-md-4 mb-2 mb-md-0">
                        <label class="form-label required">Real Mag (V, catalog)</label>
                        <input type="number" step="any" class="form-control" name="refV{{i}}_mreal" placeholder="e.g., 11.987">
                      </div>
                    </div>
                    {% endfor %}
                  </div>
                </div>

                <div class="row mt-4">
                  <div class="col-12">
                    <div class="section-title"><i class="fa-solid fa-cloud-arrow-up text-info"></i> Upload Your Star Lists</div>
                    <div class="section-subtitle">
                      Upload <b>B</b> and <b>V</b> filter files.<br>
                      Each file must have columns: <span class="astro-formula">ID</span> and <span class="astro-formula">intensity</span>. IDs must match between files for correct B–V calculation.
                    </div>
                    <label class="form-label required">B Filter (.xlsx or .csv)</label>
                    <input class="form-control mb-2" type="file" name="fileB" accept=".xlsx,.csv" required>
                    <label class="form-label required">V Filter (.xlsx or .csv)</label>
                    <input class="form-control mb-2" type="file" name="fileV" accept=".xlsx,.csv" required>
                  </div>
                </div>
                <div class="row mb-4">
                  <div class="col-12">
                    <div class="astro-options d-flex flex-wrap gap-4 justify-content-center">
                      <div class="form-check">
                        <input class="form-check-input" type="checkbox" id="use_median" name="use_median" checked>
                        <label class="form-check-label" for="use_median">Use median of reference zero points</label>
                      </div>
                      <div class="form-check">
                        <input class="form-check-input" type="checkbox" id="clip_outliers" name="clip_outliers" checked>
                        <label class="form-check-label" for="clip_outliers">Clip outlier reference stars (IQR method)</label>
                      </div>
                    </div>
                  </div>
                </div>
                <div class="row">
                  <div class="col-12 pt-2 text-center">
                    <button class="btn btn-astro btn-lg px-5 shadow" type="submit">
                      <i class="fa-solid fa-cloud-download-alt"></i> Compute &amp; Download Excel
                    </button>
                  </div>
                </div>
              </form>
            </div>
          </div>
        </div>
      </div>

      <div class="footer text-center">
        <p><span class="astro-formula">m_inst = -2.5 × log₁₀(Intensity / t_exp)</span><br>
        <span class="astro-formula">ZP<sub>i</sub> = m_real<sub>i</sub> − m_inst<sub>i</sub></span> for references.<br>
        <span class="astro-formula">m_real = m_inst + ZP</span> for output stars.<br>
        <span class="astro-formula">B–V = m_real_B − m_real_V</span> for matched stars.<br>
        <span class="text-warning"><i class="fa-solid fa-star"></i></span> <span style="color:#ffbc42">Made for astronomers & students</span>
        </p>
      </div>
    </div>
    <script>
      (() => {
        const starfield = document.querySelector('.starfield');
        for (let i=0; i<100; i++) {
          const star = document.createElement('div');
          star.className = 'star';
          const size = Math.random()*2.2+1.3;
          star.style.width = `${size}px`;
          star.style.height = `${size}px`;
          star.style.top = `${Math.random()*100}vh`;
          star.style.left = `${Math.random()*100}vw`;
          star.style.opacity = Math.random()*0.6+0.4;
          starfield.appendChild(star);
        }
      })();
    </script>
  </body>
</html>
"""

def parse_float(val):
    try:
        if val is None or val == "":
            return None
        return float(val)
    except Exception:
        return None

def robust_clip(values):
    values = np.array(values, dtype=float)
    if len(values) < 3:
        return values
    q1 = np.percentile(values, 25)
    q3 = np.percentile(values, 75)
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    return values[(values >= lower) & (values <= upper)]

def calc_zero_point(ref_prefix, exptime, use_median, clip_outliers, form):
    ref_zps = []
    ref_rows = []
    for i in [1, 2, 3]:
        name = form.get(f"{ref_prefix}{i}_name") or f"{ref_prefix}{i}"
        intensity = parse_float(form.get(f"{ref_prefix}{i}_intensity"))
        mreal = parse_float(form.get(f"{ref_prefix}{i}_mreal"))

        minst = None
        zp_i = None
        if intensity is not None and intensity > 0 and mreal is not None and exptime is not None and exptime > 0:
            minst = -2.5 * math.log10(intensity / exptime)
            zp_i = mreal - minst

        ref_rows.append({
            "name": name,
            "intensity": intensity,
            "m_inst": minst,
            "m_real": mreal,
            "zp_each": zp_i,
        })

        if zp_i is not None and np.isfinite(zp_i):
            ref_zps.append(zp_i)

    ref_zps = np.array(ref_zps, dtype=float)
    if clip_outliers and len(ref_zps) >= 3:
        clipped = robust_clip(ref_zps)
        if len(clipped) >= 1:
            ref_zps = clipped

    zp = float(median(ref_zps)) if use_median else float(np.mean(ref_zps))
    zp_std = float(np.std(ref_zps, ddof=1)) if len(ref_zps) > 1 else 0.0

    return zp, zp_std, ref_rows, len(ref_zps)

@app.route("/")
def index():
    return render_template_string(ASTRO_HTML)

@app.route("/process", methods=["POST"])
def process():
    exptime_B = parse_float(request.form.get("exptime_B"))
    exptime_V = parse_float(request.form.get("exptime_V"))
    if not exptime_B or exptime_B <= 0 or not exptime_V or exptime_V <= 0:
        flash("Please provide a positive exposure time for both B and V filters.", "danger")
        return redirect(url_for("index"))

    use_median = bool(request.form.get("use_median"))
    clip_outliers = bool(request.form.get("clip_outliers"))

    # Zero points for B and V
    zp_B, zp_B_std, ref_B_rows, n_ref_B = calc_zero_point("refB", exptime_B, use_median, clip_outliers, request.form)
    zp_V, zp_V_std, ref_V_rows, n_ref_V = calc_zero_point("refV", exptime_V, use_median, clip_outliers, request.form)

    if n_ref_B == 0 or n_ref_V == 0:
        flash("Provide at least one valid reference star for both filters.", "danger")
        return redirect(url_for("index"))

    fileB = request.files.get("fileB")
    fileV = request.files.get("fileV")
    if not fileB or not fileV:
        flash("Please upload both B and V star lists.", "danger")
        return redirect(url_for("index"))

    try:
        dfB = pd.read_csv(fileB) if fileB.filename.lower().endswith(".csv") else pd.read_excel(fileB)
        dfV = pd.read_csv(fileV) if fileV.filename.lower().endswith(".csv") else pd.read_excel(fileV)
    except Exception as e:
        flash(f"Could not read one of the files: {e}", "danger")
        return redirect(url_for("index"))

    dfB.columns = [str(c).strip() for c in dfB.columns]
    dfV.columns = [str(c).strip() for c in dfV.columns]
    colsB_lower = {c.lower(): c for c in dfB.columns}
    colsV_lower = {c.lower(): c for c in dfV.columns}

    col_id_B = None
    col_id_V = None
    for candidate in ["id", "name", "star_id"]:
        if candidate in colsB_lower and col_id_B is None:
            col_id_B = colsB_lower[candidate]
        if candidate in colsV_lower and col_id_V is None:
            col_id_V = colsV_lower[candidate]
    col_intensity_B = None
    col_intensity_V = None
    for candidate in ["intensity", "flux", "counts"]:
        if candidate in colsB_lower and col_intensity_B is None:
            col_intensity_B = colsB_lower[candidate]
        if candidate in colsV_lower and col_intensity_V is None:
            col_intensity_V = colsV_lower[candidate]

    if col_id_B is None or col_intensity_B is None:
        flash("Your B filter file must include 'ID' and 'intensity' columns.", "danger")
        return redirect(url_for("index"))
    if col_id_V is None or col_intensity_V is None:
        flash("Your V filter file must include 'ID' and 'intensity' columns.", "danger")
        return redirect(url_for("index"))

    with np.errstate(divide='ignore', invalid='ignore'):
        dfB["m_inst_B"] = -2.5 * np.log10(dfB[col_intensity_B].astype(float) / exptime_B)
    dfB["zero_point_B"] = zp_B
    dfB["real_magnitude_B"] = dfB["m_inst_B"] + zp_B

    with np.errstate(divide='ignore', invalid='ignore'):
        dfV["m_inst_V"] = -2.5 * np.log10(dfV[col_intensity_V].astype(float) / exptime_V)
    dfV["zero_point_V"] = zp_V
    dfV["real_magnitude_V"] = dfV["m_inst_V"] + zp_V

    merged = pd.merge(
        dfB[[col_id_B, col_intensity_B, "real_magnitude_B"]],
        dfV[[col_id_V, col_intensity_V, "real_magnitude_V"]],
        left_on=col_id_B, right_on=col_id_V, suffixes=("_B", "_V")
    )
    merged["B-V"] = merged["real_magnitude_B"] - merged["real_magnitude_V"]

    meta = pd.DataFrame({
        "key": [
            "image_info",
            "exposure_time_B",
            "zero_point_B",
            "zero_point_B_std",
            "num_valid_B_ref",
            "exposure_time_V",
            "zero_point_V",
            "zero_point_V_std",
            "num_valid_V_ref",
            "zp_method",
            "outlier_clip"
        ],
        "value": [
            request.form.get("image_info") or "",
            exptime_B,
            zp_B,
            zp_B_std,
            n_ref_B,
            exptime_V,
            zp_V,
            zp_V_std,
            n_ref_V,
            "median" if use_median else "mean",
            bool(clip_outliers),
        ]
    })

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
        merged.to_excel(writer, index=False, sheet_name="Stars_BV")
        pd.DataFrame(ref_B_rows).to_excel(writer, index=False, sheet_name="References_B")
        pd.DataFrame(ref_V_rows).to_excel(writer, index=False, sheet_name="References_V")
        meta.to_excel(writer, index=False, sheet_name="Meta")
    output.seek(0)

    out_name = "real_magnitudes_BV_output.xlsx"
    return send_file(output, as_attachment=True, download_name=out_name, mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)