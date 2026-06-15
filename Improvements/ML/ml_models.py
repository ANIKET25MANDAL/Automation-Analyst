"""
================================================================
IMPROVEMENT 4 — MACHINE LEARNING MODULE
Sales Forecasting, Anomaly Detection, Demand Prediction
================================================================
Install: pip install scikit-learn pandas numpy
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
from sklearn.ensemble import RandomForestRegressor, IsolationForest, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score
import warnings
warnings.filterwarnings("ignore")

BASE_DIR = Path(__file__).parent.parent.parent / "MIS Reports"
DATA_DIR = BASE_DIR / "data"
REPORT_DIR = BASE_DIR / "reports"

def load(dept: str) -> pd.DataFrame:
    files = {"sales":"sales_data.csv","hr":"hr_data.csv","finance":"finance_data.csv",
             "inventory":"inventory_data.csv","service":"service_data.csv","production":"production_data.csv"}
    path = DATA_DIR / files.get(dept.lower(), "")
    if path.exists():
        df = pd.read_csv(path)
        df.columns = df.columns.str.strip()
        return df
    return pd.DataFrame()

def section(title):
    print(f"\n{'='*60}\n  {title}\n{'='*60}")

# ================================================================
# 1. SALES FORECASTING
# ================================================================
class SalesForecaster:

    def prepare_features(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df["Date"]  = pd.to_datetime(df["Date"], errors="coerce")
        df["Total"] = pd.to_numeric(df["Total"], errors="coerce").fillna(0)
        df["Qty"]   = pd.to_numeric(df["Qty"],   errors="coerce").fillna(0)
        df["DayOfWeek"]   = df["Date"].dt.dayofweek
        df["Month"]       = df["Date"].dt.month
        df["Week"]        = df["Date"].dt.isocalendar().week.astype(int)
        df["IsWeekend"]   = (df["DayOfWeek"] >= 5).astype(int)
        df["DayOfMonth"]  = df["Date"].dt.day
        df["Region_Code"] = df["Region"].astype("category").cat.codes if "Region" in df.columns else 0
        df["Cat_Code"]    = df["Category"].astype("category").cat.codes if "Category" in df.columns else 0
        return df

    def train(self, df: pd.DataFrame) -> dict:
        section("ML: Sales Forecast Model Training")
        df = self.prepare_features(df)
        features  = ["DayOfWeek","Month","Week","IsWeekend","DayOfMonth","Qty","Region_Code","Cat_Code"]
        available = [f for f in features if f in df.columns]
        X = df[available].fillna(0)
        y = df["Total"]

        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

        models = {
            "Random Forest":   RandomForestRegressor(n_estimators=100, random_state=42),
            "Gradient Boost":  GradientBoostingRegressor(n_estimators=100, random_state=42),
            "Linear Regression": LinearRegression(),
        }

        results = {}
        best_model, best_score = None, -np.inf
        for name, model in models.items():
            model.fit(X_train, y_train)
            preds = model.predict(X_test)
            mae   = mean_absolute_error(y_test, preds)
            r2    = r2_score(y_test, preds)
            print(f"  {name:<25}: MAE={mae:,.0f}  R2={r2:.3f}")
            results[name] = {"mae": round(mae,2), "r2": round(r2,3), "model": model}
            if r2 > best_score:
                best_score = r2
                best_model = model
                self.best_name = name
                self.features  = available

        self.model   = best_model
        self.scaler  = StandardScaler().fit(X_train)
        print(f"\n  Best Model: {self.best_name} (R2={best_score:.3f})")
        return results

    def forecast_next_days(self, days=30) -> pd.DataFrame:
        """Forecast revenue for next N days"""
        section(f"ML: Sales Forecast — Next {days} Days")
        df    = load("sales")
        self.train(df)
        preds = []
        today = datetime.today()
        for i in range(1, days+1):
            future = today + timedelta(days=i)
            row = {
                "DayOfWeek":  future.weekday(),
                "Month":      future.month,
                "Week":       future.isocalendar()[1],
                "IsWeekend":  int(future.weekday() >= 5),
                "DayOfMonth": future.day,
                "Qty":        7,
                "Region_Code":2,
                "Cat_Code":   1,
            }
            X_pred = pd.DataFrame([{f: row.get(f,0) for f in self.features}])
            revenue = max(self.model.predict(X_pred)[0], 0)
            preds.append({"Date": future.strftime("%Y-%m-%d"), "Forecast_Revenue": round(revenue, 2)})

        df_pred = pd.DataFrame(preds)
        print(f"\n  Total Forecast ({days}d): Rs {df_pred['Forecast_Revenue'].sum():,.0f}")
        print(f"  Avg Daily Forecast:     Rs {df_pred['Forecast_Revenue'].mean():,.0f}")
        print(df_pred.to_string(index=False))
        return df_pred

    def feature_importance(self) -> pd.DataFrame:
        if not hasattr(self, "model") or not hasattr(self.model, "feature_importances_"):
            return pd.DataFrame()
        imp = pd.DataFrame({
            "Feature":    self.features,
            "Importance": self.model.feature_importances_
        }).sort_values("Importance", ascending=False)
        section("ML: Feature Importance")
        print(imp.to_string(index=False))
        return imp


# ================================================================
# 2. ANOMALY DETECTION
# ================================================================
class AnomalyDetector:

    def detect_sales_anomalies(self) -> pd.DataFrame:
        section("ML: Sales Anomaly Detection")
        df = load("sales")
        df["Total"] = pd.to_numeric(df["Total"], errors="coerce").fillna(0)
        df["Qty"]   = pd.to_numeric(df["Qty"],   errors="coerce").fillna(0)
        features = df[["Total","Qty"]].fillna(0)
        iso = IsolationForest(contamination=0.1, random_state=42)
        df["Anomaly"]       = iso.fit_predict(features)
        df["Anomaly_Score"] = iso.score_samples(features)
        anomalies = df[df["Anomaly"] == -1]
        print(f"  Anomalies Found: {len(anomalies)}")
        if not anomalies.empty:
            print(anomalies[["Date","Rep Name","Total","Qty","Anomaly_Score"]].to_string(index=False))
        return anomalies

    def detect_finance_anomalies(self) -> pd.DataFrame:
        section("ML: Finance Anomaly Detection")
        df = load("finance")
        df["Net Amount"] = pd.to_numeric(df["Net Amount"], errors="coerce").fillna(0)
        df["Tax"]        = pd.to_numeric(df["Tax"],        errors="coerce").fillna(0)
        features = df[["Net Amount","Tax"]].fillna(0)
        iso = IsolationForest(contamination=0.1, random_state=42)
        df["Anomaly"] = iso.fit_predict(features)
        anomalies = df[df["Anomaly"] == -1]
        print(f"  Finance Anomalies: {len(anomalies)}")
        if not anomalies.empty:
            print(anomalies[["Date","Voucher No","Type","Net Amount"]].to_string(index=False))
        return anomalies

    def detect_production_anomalies(self) -> pd.DataFrame:
        section("ML: Production Anomaly Detection")
        df = load("production")
        for col in ["Efficiency %","Defects","Downtime (Hrs)"]:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
        features = df[["Efficiency %","Defects","Downtime (Hrs)"]].fillna(0)
        iso = IsolationForest(contamination=0.1, random_state=42)
        df["Anomaly"] = iso.fit_predict(features)
        anomalies = df[df["Anomaly"] == -1]
        print(f"  Production Anomalies: {len(anomalies)}")
        if not anomalies.empty:
            print(anomalies[["Batch No","Product","Efficiency %","Defects","Downtime (Hrs)"]].to_string(index=False))
        return anomalies

    def run_all(self) -> dict:
        return {
            "sales":      self.detect_sales_anomalies(),
            "finance":    self.detect_finance_anomalies(),
            "production": self.detect_production_anomalies(),
        }


# ================================================================
# 3. DEMAND PREDICTION (Inventory)
# ================================================================
class DemandPredictor:

    def predict_demand(self) -> pd.DataFrame:
        section("ML: Inventory Demand Prediction")
        df = load("inventory")
        df["Stock Out"]     = pd.to_numeric(df["Stock Out"],     errors="coerce").fillna(0)
        df["Current Stock"] = pd.to_numeric(df["Current Stock"], errors="coerce").fillna(0)
        df["Reorder Level"] = pd.to_numeric(df["Reorder Level"], errors="coerce").fillna(0)
        df["Unit Cost"]     = pd.to_numeric(df["Unit Cost"],     errors="coerce").fillna(0)
        df["Cat_Code"]      = df["Category"].astype("category").cat.codes if "Category" in df.columns else 0

        X = df[["Stock Out","Reorder Level","Unit Cost","Cat_Code"]].fillna(0)
        y = df["Stock Out"]

        model = RandomForestRegressor(n_estimators=50, random_state=42)
        model.fit(X, y)
        df["Predicted_Demand"] = model.predict(X).round(0).astype(int)
        df["Days_Until_Stockout"] = np.where(
            df["Predicted_Demand"] > 0,
            (df["Current Stock"] / df["Predicted_Demand"] * 30).round(1),
            999
        )
        df["Reorder_Urgency"] = pd.cut(df["Days_Until_Stockout"],
            bins=[-np.inf,7,14,30,np.inf],
            labels=["URGENT","HIGH","MEDIUM","LOW"])

        out = df[["SKU","Item Name","Current Stock","Predicted_Demand","Days_Until_Stockout","Reorder_Urgency"]] \
                .sort_values("Days_Until_Stockout")
        print(out.to_string(index=False))
        return out


# ================================================================
# 4. SERVICE TICKET PRIORITY PREDICTION
# ================================================================
class TicketClassifier:

    def predict_resolution_time(self) -> pd.DataFrame:
        section("ML: Ticket Resolution Time Prediction")
        df = load("service")
        df["TAT (Days)"]   = pd.to_numeric(df["TAT (Days)"],   errors="coerce").fillna(0)
        df["Satisfaction"] = pd.to_numeric(df["Satisfaction"], errors="coerce").fillna(3)
        df["Priority_Code"]    = df["Priority"].map({"Critical":4,"High":3,"Medium":2,"Low":1}).fillna(2)
        df["IssueType_Code"]   = df["Issue Type"].astype("category").cat.codes if "Issue Type" in df.columns else 0
        df["AssignedTo_Code"]  = df["Assigned To"].astype("category").cat.codes if "Assigned To" in df.columns else 0

        X = df[["Priority_Code","IssueType_Code","AssignedTo_Code"]].fillna(0)
        y = df["TAT (Days)"]

        model = GradientBoostingRegressor(n_estimators=50, random_state=42)
        model.fit(X, y)
        df["Predicted_TAT"] = model.predict(X).round(1)
        df["Risk_Level"] = pd.cut(df["Predicted_TAT"],
            bins=[-np.inf,1,2,4,np.inf],
            labels=["LOW","MEDIUM","HIGH","CRITICAL"])

        out = df[["Ticket ID","Customer","Priority","Predicted_TAT","Risk_Level"]] \
                .sort_values("Predicted_TAT", ascending=False).head(10)
        print(out.to_string(index=False))
        return out


# ================================================================
# 5. HR ATTRITION RISK
# ================================================================
class AttritionPredictor:

    def predict_attrition_risk(self) -> pd.DataFrame:
        section("ML: HR Attrition Risk Prediction")
        df = load("hr")
        df["Salary"]        = pd.to_numeric(df["Salary"],        errors="coerce").fillna(0)
        df["Leave Balance"] = pd.to_numeric(df["Leave Balance"], errors="coerce").fillna(0)
        df["Join Date"]     = pd.to_datetime(df["Join Date"],    errors="coerce")
        df["Tenure_Days"]   = (pd.Timestamp.today() - df["Join Date"]).dt.days.fillna(0)
        df["Dept_Code"]     = df["Department"].astype("category").cat.codes if "Department" in df.columns else 0
        df["Desig_Code"]    = df["Designation"].astype("category").cat.codes if "Designation" in df.columns else 0

        # Risk score based on heuristics (use real labels when available)
        df["Risk_Score"] = (
            (df["Leave Balance"] < 3).astype(int) * 30 +
            (df["Salary"] < df["Salary"].median()).astype(int) * 25 +
            (df["Tenure_Days"] < 365).astype(int) * 20 +
            (df["Tenure_Days"] > 3650).astype(int) * 15 +
            (df["Status"] != "Active").astype(int) * 10
        )

        df["Attrition_Risk"] = pd.cut(df["Risk_Score"],
            bins=[-np.inf,20,40,60,np.inf],
            labels=["LOW","MEDIUM","HIGH","CRITICAL"])

        out = df[["Emp ID","Name","Department","Salary","Leave Balance","Tenure_Days","Risk_Score","Attrition_Risk"]] \
                .sort_values("Risk_Score", ascending=False)
        print(out.to_string(index=False))
        return out


# ================================================================
# RUN ALL ML MODELS
# ================================================================
def run_all_ml():
    section("RUNNING ALL ML MODELS")
    results = {}

    print("\n>>> Sales Forecasting")
    forecaster = SalesForecaster()
    results["forecast"]    = forecaster.forecast_next_days(30)
    results["feat_imp"]    = forecaster.feature_importance()

    print("\n>>> Anomaly Detection")
    detector = AnomalyDetector()
    results["anomalies"]   = detector.run_all()

    print("\n>>> Demand Prediction")
    results["demand"]      = DemandPredictor().predict_demand()

    print("\n>>> Ticket Resolution Prediction")
    results["tickets"]     = TicketClassifier().predict_resolution_time()

    print("\n>>> Attrition Risk")
    results["attrition"]   = AttritionPredictor().predict_attrition_risk()

    # Export all to Excel
    from pandas import ExcelWriter
    writer = ExcelWriter(REPORT_DIR / f"ML_Insights_{datetime.today().strftime('%Y%m%d')}.xlsx", engine="openpyxl")
    if isinstance(results["forecast"], pd.DataFrame):
        results["forecast"].to_excel(writer, sheet_name="Sales_Forecast", index=False)
    if isinstance(results["demand"], pd.DataFrame):
        results["demand"].to_excel(writer, sheet_name="Demand_Forecast", index=False)
    if isinstance(results["tickets"], pd.DataFrame):
        results["tickets"].to_excel(writer, sheet_name="Ticket_Risk", index=False)
    if isinstance(results["attrition"], pd.DataFrame):
        results["attrition"].to_excel(writer, sheet_name="Attrition_Risk", index=False)
    writer.close()
    print(f"\n  [SAVED] ML_Insights_{datetime.today().strftime('%Y%m%d')}.xlsx")
    return results


if __name__ == "__main__":
    run_all_ml()
