# Chiến lược Modeling (Dự báo giá đóng cửa phiên T+1)

## 1. Biến mục tiêu (Target)
Thay vì dự báo trực tiếp giá đóng cửa (chuỗi không dừng), toàn bộ mô hình dự báo **lợi suất ngày kế tiếp**:

$$r_{t+1} = \frac{\text{Close}_{t+1} - \text{Close}_t}{\text{Close}_t}$$

Sau đó quy đổi ngược về giá đóng cửa dự báo:

$$\widehat{\text{Close}}_{t+1} = \text{Close}_t \times (1 + \hat{r}_{t+1})$$

## 2. Các mô hình triển khai
1. **Baseline (Last Value / MA5)**: Mốc chuẩn tối thiểu để kiểm chứng giá trị gia tăng của mô hình ML/DL.
2. **ARIMA**: Mô hình chuỗi thời gian thống kê cổ điển trên chuỗi `return_1d`, dự báo cuốn chiếu 1-step-ahead.
3. **XGBoost & Random Forest**: Mô hình cây quyết định khai thác 14 chỉ báo kỹ thuật dạng bảng từ `mart_stock_features`.
4. **RNN & LSTM (PyTorch)**: Mạng nơ-ron hồi quy 2 lớp học mẫu chuỗi 20 phiên gần nhất (`seq_len=20`) với `StandardScaler` chỉ fit trên tập train và hàm mất mát `HuberLoss`.
