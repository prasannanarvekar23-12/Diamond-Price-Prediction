
import requests
import webbrowser
import threading
from flask import Flask, request, render_template

from src.DiamondPricePrediction.pipelines.Prediction_Pipeline import (
    CustomData,
    PredictPipeline
)

app = Flask(__name__)

# Used only if the live exchange-rate service is unavailable.
# Replace this example fallback with a verified current rate.
FALLBACK_USD_TO_INR = 90.0


def get_usd_to_inr_rate():
    try:
        response = requests.get(
            "https://open.er-api.com/v6/latest/USD",
            timeout=5
        )
        response.raise_for_status()

        data = response.json()

        if data.get("result") == "success":
            return data["rates"]["INR"], "Live exchange rate"

    except (requests.RequestException, KeyError, TypeError, ValueError):
        pass

    return FALLBACK_USD_TO_INR, "Approximate fallback rate"


def format_inr(amount):
    whole, decimal = f"{amount:.2f}".split(".")

    if len(whole) > 3:
        last_three = whole[-3:]
        remaining = whole[:-3]
        groups = []

        while remaining:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]

        whole = ",".join(groups + [last_three])

    return f"₹{whole}.{decimal}"


@app.route("/", methods=["GET", "POST"])
def predict_datapoint():

    if request.method == "GET":
        return render_template("form.html")

    try:
        data = CustomData(
            carat=float(request.form.get("carat")),
            depth=float(request.form.get("depth")),
            table=float(request.form.get("table")),
            x=float(request.form.get("x")),
            y=float(request.form.get("y")),
            z=float(request.form.get("z")),
            cut=request.form.get("cut"),
            color=request.form.get("color"),
            clarity=request.form.get("clarity")
        )

        final_data = data.get_data_as_dataframe()

        predict_pipeline = PredictPipeline()
        prediction = predict_pipeline.predict(final_data)

        usd_price = max(0, float(prediction[0]))

        exchange_rate, rate_source = get_usd_to_inr_rate()

        inr_price = usd_price * exchange_rate

        return render_template(
            "result.html",
            usd_price=f"${usd_price:,.2f}",
            inr_price=format_inr(inr_price),
            exchange_rate=f"{exchange_rate:.2f}",
            rate_source=rate_source
        )

    except (ValueError, TypeError):
        return "Please enter valid numeric values for all measurements.", 400


if __name__ == '__main__':
    url = "http://127.0.0.1:8080/"

    threading.Timer(1.5, lambda: webbrowser.open(url)).start()

    app.run(
        host="127.0.0.1",
        port=8080,
        debug=True,
        use_reloader=False
    )