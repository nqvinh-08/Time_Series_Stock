# Đánh giá và Walk-Forward Backtesting

- **Không shuffle dữ liệu**: Mọi bước chia tập huấn luyện/kiểm thử đều tuân thủ nghiêm ngặt thứ tự thời gian.
- **Expanding Window Walk-Forward**: Bắt đầu từ tối thiểu 180 phiên (`WF_MIN_TRAIN_SIZE=180`), trượt bước 20 phiên (`WF_STEP_SIZE=20`) và giữ 6 fold gần nhất (`WF_MAX_FOLDS=6`).
- **Bộ chỉ số đồng nhất Python & dbt**:
  - `MAE`, `RMSE`, `MAPE` (trên giá quy đổi).
  - `R² Price` và `R² Return`.
  - `Directional Accuracy` (% dự đoán đúng chiều tăng/giảm phiên $t+1$).
