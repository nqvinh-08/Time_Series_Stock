import numpy as np


def compute_metrics(
    actual_close: np.ndarray,
    predicted_close: np.ndarray,
    actual_return: np.ndarray,
    predicted_return: np.ndarray,
) -> dict[str, float]:
    """Tính bộ chỉ số khớp 100% với công thức SQL trong mart_model_comparison.sql."""
    actual_close = np.asarray(actual_close, dtype=np.float64)
    predicted_close = np.asarray(predicted_close, dtype=np.float64)
    actual_return = np.asarray(actual_return, dtype=np.float64)
    predicted_return = np.asarray(predicted_return, dtype=np.float64)

    abs_err = np.abs(predicted_close - actual_close)
    sq_err = (predicted_close - actual_close) ** 2
    denom = np.where(actual_close == 0, np.nan, actual_close)
    mape = np.nanmean(abs_err / denom)

    var_price = np.var(actual_close)
    r2_price = 1.0 - np.mean(sq_err) / var_price if var_price > 0 else np.nan

    ret_abs_err = np.abs(predicted_return - actual_return)
    ret_sq_err = (predicted_return - actual_return) ** 2
    var_ret = np.var(actual_return)
    r2_return = 1.0 - np.mean(ret_sq_err) / var_ret if var_ret > 0 else np.nan

    dir_acc = np.mean(np.sign(predicted_return) == np.sign(actual_return))

    return {
        "n_predictions": int(len(actual_close)),
        "mae": float(np.mean(abs_err)),
        "rmse": float(np.sqrt(np.mean(sq_err))),
        "mape": float(mape),
        "r2_price": float(r2_price),
        "return_mae": float(np.mean(ret_abs_err)),
        "return_rmse": float(np.sqrt(np.mean(ret_sq_err))),
        "r2_return": float(r2_return),
        "directional_accuracy": float(dir_acc),
    }
