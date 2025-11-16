import streamlit as st
from math import inf

# ============================================
# Core financial model (same as Excel Option B)
# ============================================

def compute_model(PA0, PB0, QA, QB, dA, dB, tax_coeff, merch_tax, misc_cost, merch_pre_tax):
    # Discounted FOB prices
    PA = PA0 * (1 - dA)
    PB = PB0 * (1 - dB)

    # Liquor totals
    liquor_pre0 = PA0 * QA + PB0 * QB            # before discount (pre-tax)
    liquor_pre = PA * QA + PB * QB              # after discount (pre-tax)
    discount_total = liquor_pre0 - liquor_pre   # total discount

    # After-tax values
    liquor_post = liquor_pre * tax_coeff
    merch_post = merch_pre_tax * (1 + merch_tax)

    # Overhead per bottle
    Q_tot = QA + QB
    overhead_per_bottle = (merch_post + misc_cost) / Q_tot if Q_tot > 0 else 0.0

    # Final post-tax unit costs
    unitA = PA * tax_coeff + overhead_per_bottle
    unitB = PB * tax_coeff + overhead_per_bottle

    # Barter coefficient
    k = merch_pre_tax / discount_total if discount_total > 0 else None

    return {
        "PA": PA,
        "PB": PB,
        "liquor_pre0": liquor_pre0,
        "liquor_pre": liquor_pre,
        "discount_total": discount_total,
        "liquor_post": liquor_post,
        "merch_post": merch_post,
        "Q_tot": Q_tot,
        "overhead_per_bottle": overhead_per_bottle,
        "unitA": unitA,
        "unitB": unitB,
        "k": k,
    }


def objective(unitA, unitB, targetA, targetB):
    return (unitA - targetA) ** 2 + (unitB - targetB) ** 2


# ============================================
# Closed-form M* for given discounts
# ============================================

def optimal_M_for_discounts(
    PA0, PB0, QA, QB,
    dA, dB,
    tax_coeff, merch_tax,
    misc_cost,
    targetA, targetB,
    enforce_min_k=False,
    k_min=0.0,
):
    Q_tot = QA + QB
    if Q_tot == 0:
        return 0.0

    # Discounted FOB
    PA = PA0 * (1 - dA)
    PB = PB0 * (1 - dB)

    # Overhead slope wrt M
    a = (1.0 + merch_tax) / Q_tot
    base_overhead = misc_cost / Q_tot

    baseA = PA * tax_coeff + base_overhead
    baseB = PB * tax_coeff + base_overhead

    # Unconstrained optimum
    numerator = (targetA + targetB) - (baseA + baseB)
    M_star = numerator / (2.0 * a) if a != 0 else 0.0

    # Clamp M ≥ 0
    if M_star < 0:
        M_star = 0.0

    # Enforce minimum k if requested
    if enforce_min_k:
        discount_total = PA0 * dA * QA + PB0 * dB * QB
        if discount_total > 0:
            M_min = k_min * discount_total
            if M_star < M_min:
                M_star = M_min

    return M_star


# ============================================
# Grid optimization over dA, dB
# ============================================

def optimize(
    PA0, PB0, QA, QB,
    tax_coeff, merch_tax,
    misc_cost,
    targetA, targetB,
    max_discount, step,
    enforce_min_k=False,
    k_min=0.0,
):
    best = None
    best_obj = inf

    d = 0.0
    while d <= max_discount + 1e-9:
        d2 = 0.0
        while d2 <= max_discount + 1e-9:
            dA = d
            dB = d2

            M_star = optimal_M_for_discounts(
                PA0, PB0, QA, QB,
                dA, dB,
                tax_coeff, merch_tax,
                misc_cost,
                targetA, targetB,
                enforce_min_k=enforce_min_k,
                k_min=k_min,
            )

            res = compute_model(
                PA0, PB0, QA, QB,
                dA, dB,
                tax_coeff, merch_tax,
                misc_cost,
                M_star,
            )
            obj = objective(res["unitA"], res["unitB"], targetA, targetB)

            if obj < best_obj:
                best_obj = obj
                best = {
                    "dA": dA,
                    "dB": dB,
                    "M": M_star,
                    "metrics": res,
                    "objective": obj,
                }

            d2 += step
        d += step

    return best


# ============================================
# Streamlit UI
# ============================================

st.set_page_config(page_title="New Riff – Korea Barter Optimizer", layout="wide")

st.title("BiB Bourbon / Rye – Korea Barter Pricing Optimizer")

# -------------------------
# Overview Card (white, short)
# -------------------------

overview_card = """
<div style="
    border-radius:18px;
    padding:24px 26px;
    background:#ffffff;
    border:1px solid rgba(0,0,0,0.08);
    box-shadow:0 10px 28px rgba(0,0,0,0.12);
    color:#222;
    font-family:-apple-system,BlinkMacSystemFont,system-ui,sans-serif;
">

  <div style="display:flex; align-items:center; gap:10px; margin-bottom:12px;">
    <span style="font-size:26px;">🧭</span>
    <h2 style="margin:0; font-weight:700; font-size:20px; color:#111;">
      Why a Different Pricing Structure Is Needed in Korea
    </h2>
  </div>

  <p style="font-size:15px; line-height:1.55; margin-bottom:14px;">
    Korea imposes <b>one of the world’s highest tax loads</b> on imported whiskey.
    Compounded liquor taxes, customs duties, VAT, and surcharges increase final cost by about
    <b>+113% above FOB</b>, making craft whiskey significantly more expensive on shelf.
  </p>

  <p style="font-size:15px; line-height:1.55; margin-bottom:16px;">
    To build realistic price competitiveness for New Riff in Korea, we need a structure that
    lowers the FOB price while preserving your margin through <b>controlled merchandise revenue</b>.
  </p>

  <div style="display:flex; align-items:center; gap:10px; margin:10px 0 6px;">
    <span style="font-size:22px;">📊</span>
    <h3 style="margin:0; font-size:17px; font-weight:600; color:#111;">Benefits of This Approach</h3>
  </div>

  <ul style="font-size:15px; line-height:1.55; margin-left:14px; margin-bottom:18px;">
    <li><b>Korea:</b> Achieves competitive post-tax unit cost</li>
    <li><b>New Riff:</b> Recovers value through merchandise</li>
    <li><b>Both:</b> Align using transparent economic metrics</li>
  </ul>

  <div style="display:flex; align-items:center; gap:10px; margin-bottom:8px;">
    <span style="font-size:22px;">🤝</span>
    <h3 style="margin:0; font-size:17px; font-weight:600; color:#111;">What This Dashboard Shows</h3>
  </div>

  <p style="font-size:15px; line-height:1.55;">
    A real-time model of the <b>discount ↔ merchandise</b> balance, enabling both sides to evaluate
    a fair, data-driven pricing structure for New Riff’s entry into Korea.
  </p>

</div>
"""

st.markdown(overview_card, unsafe_allow_html=True)

st.markdown("")

# -------------------------
# Global Parameters (no sidebar)
# -------------------------

st.markdown("## Global Parameters")

colA, colB, colC, colD = st.columns(4)

with colA:
    tax_coeff = st.number_input("Liquor Tax Multiplier", 1.0, 3.0, 2.13, 0.01)
    merch_tax = st.number_input("Merchandise Tax Rate", 0.0, 1.0, 0.10, 0.01)

with colB:
    PA0 = st.number_input("Bourbon FOB", 0.0, 50.0, 24.5, 1.0)
    PB0 = st.number_input("Rye FOB", 0.0, 50.0, 27.5, 1.0)

with colC:
    QA = st.number_input("Bourbon Qty", 0, 500, 250, 10)
    QB = st.number_input("Rye Qty", 0, 500, 250, 10)

with colD:
    misc_cost = st.number_input("Other Costs", 0.0, 10000.0, 9000.0, 100.0)
    targetA = st.number_input("Target Bourbon Unit Cost", 0.0, 100.0, 54.8, 1.0)
    targetB = st.number_input("Target Rye Unit Cost", 0.0, 100.0, 61.6, 1.0)

st.markdown("### Optimization Settings")

colX, colY, colZ = st.columns(3)
with colX:
    max_discount = st.slider("Max Discount Allowed (d_A, d_B)", 0.0, 0.7, 0.5, 0.05)
with colY:
    step = st.select_slider("Discount Grid Step", [0.01, 0.02, 0.05, 0.1], value=0.02)
with colZ:
    enforce_min_k = st.checkbox("Enforce Minimum Barter Coefficient (k ≥ Multiple)", True)
    k_min = st.number_input("Minimum k (Multiple)", 0.0, 10.0, 1.1, 0.1) if enforce_min_k else 0.0

st.markdown("---")

# -------------------------
# Optimization Only (no manual scenario)
# -------------------------

st.header("Optimized Scenario (Automatic Only)")

st.markdown(
    """
Click **Run Optimization** to search over discount rates for Bourbon and Rye.  
For each pair (d_A, d_B), the model chooses the merchandise spend **M** that best matches your target unit costs.
"""
)

if st.button("Run Optimization"):
    best = optimize(
        PA0, PB0, QA, QB,
        tax_coeff, merch_tax,
        misc_cost,
        targetA, targetB,
        max_discount, step,
        enforce_min_k=enforce_min_k,
        k_min=k_min,
    )

    if best is None:
        st.error("No feasible solution found. Please check inputs.")
    else:
        res = best["metrics"]

        st.subheader("Optimal Decision Variables")

        c1, c2, c3 = st.columns(3)
        c1.metric("Bourbon Discount d_A*", f"{best['dA'] * 100:.1f} %")
        c2.metric("Rye Discount d_B*", f"{best['dB'] * 100:.1f} %")
        c3.metric("Merchandise Spend M* (pre-tax)", f"{best['M']:,.0f}")

        st.subheader("Optimized Results")

        r1, r2, r3 = st.columns(3)
        r1.metric(
            "Bourbon Unit Cost (post-tax)",
            f"{res['unitA']:,.0f}",
            f"{res['unitA'] - targetA:,.0f} vs target",
        )
        r2.metric(
            "Rye Unit Cost (post-tax)",
            f"{res['unitB']:,.0f}",
            f"{res['unitB'] - targetB:,.0f} vs target",
        )

        if res["k"] is None:
            k_str = "N/A"
            k_delta = ""
        else:
            k_str = f"{res['k']:.2f}"
            k_delta = f"{res['k'] - k_min:+.2f} vs k_min" if enforce_min_k else ""
        r3.metric("Barter Coefficient k*", k_str, k_delta)

        st.caption(f"Objective Value (distance to targets): {best['objective']:,.0f}")

        with st.expander("Detailed Breakdown"):
            st.write(f"Discounted Bourbon FOB (P_A): {res['PA']:,.0f}")
            st.write(f"Discounted Rye FOB (P_B): {res['PB']:,.0f}")
            st.write(f"Liquor total before discount: {res['liquor_pre0']:,.0f}")
            st.write(f"Liquor total after discount (pre-tax): {res['liquor_pre']:,.0f}")
            st.write(f"Liquor total after tax: {res['liquor_post']:,.0f}")
            st.write(f"Merchandise after tax: {res['merch_post']:,.0f}")
            st.write(f"Total discount amount: {res['discount_total']:,.0f}")
            st.write(f"Total bottles Q_tot: {res['Q_tot']:,.0f}")
            st.write(f"Overhead per bottle: {res['overhead_per_bottle']:,.0f}")
else:
    st.info("Adjust the parameters above, then click **Run Optimization** to see the optimized barter structure.")
