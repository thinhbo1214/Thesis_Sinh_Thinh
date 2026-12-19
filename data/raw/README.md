# data/raw: dữ liệu X5 RetailHero (không đẩy lên GitHub)

Các file trong thư mục này bị `.gitignore` chặn vì quá lớn. Mỗi người tự tải về máy.

Nguồn: cuộc thi X5 RetailHero Uplift Modeling, https://ods.ai/competitions/x5-retailhero-uplift-modeling
(hoặc hàm `fetch_x5` của scikit-uplift).

| File | Dùng ở đâu |
|---|---|
| `purchases.csv` (~4,5 GB) | `src/data_driven/features.py` |
| `clients.csv` | `src/data_driven/features.py` |
| `uplift_train.csv` | `features.py`, `run.py` |
| `products.csv`, `uplift_test.csv`, `uplift_sample_submission.csv` | chưa dùng |
