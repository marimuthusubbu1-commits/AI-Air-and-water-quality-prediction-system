# AI-Based Crop Disease Detection: Experimental Results & Technical Report

**Project Title:** AI-Based Crop Disease Detection (B.Tech AI&DS Mini Project)  
**Author:** ML Engineering Team  
**Evaluation Date:** October 2026  
**Pipeline:** Leaf Photograph $\rightarrow$ Image Preprocessing (Resize, Median Denoising, Normalization) $\rightarrow$ Deep Convolutional Neural Network $\rightarrow$ Disease Classification & Confidence Calibration $\rightarrow$ Agronomic Prevention/Treatment Guidance $\rightarrow$ Interactive Web & REST UI (Flask / Streamlit).

---

## 1. Environment & Hardware Specifications

| Component | Specification / Version |
| :--- | :--- |
| **Operating System** | Windows 10/11 x64 (`win32`) |
| **Python Version** | 3.10.0 (`CPython 64-bit`) |
| **TensorFlow Version** | 2.21.0 |
| **Keras Version** | 3.12.4 |
| **OpenCV Version** | 4.12.0 / 4.13.0 |
| **Scikit-Learn Version** | 1.7.2 |
| **Matplotlib Version** | 3.10.9 |
| **Flask Version** | 3.1.3 |
| **Streamlit Version** | 1.65.0 |
| **Acceleration Device** | CPU (`PhysicalDevice(name='/physical_device:CPU:0', device_type='CPU')`) |
| **GPU Status** | Native CPU execution (TensorFlow >= 2.11 does not provide native Windows GPU support without WSL2 or TensorFlow-DirectML plugin) |

---

## 2. Dataset Summary & Class Distribution

The training and evaluation pipeline utilizes the standard **PlantVillage** color leaf dataset containing **38 distinct crop-disease classes** spanning 14 agricultural plant species (Apple, Blueberry, Cherry, Corn/Maize, Grape, Orange, Peach, Pepper Bell, Potato, Raspberry, Soybean, Squash, Strawberry, Tomato).

- **Total Classes:** 38
- **Total Color Images:** 54,305
- **Class Distribution Figure:** `results/class_distribution.png`

### Detailed Per-Class Breakdown

| # | Class Name | Images | Proportion |
| :---: | :--- | :---: | :---: |
| 1 | `Apple___Apple_scab` | 630 | 1.16% |
| 2 | `Apple___Black_rot` | 621 | 1.14% |
| 3 | `Apple___Cedar_apple_rust` | 275 | 0.51% |
| 4 | `Apple___healthy` | 1,645 | 3.03% |
| 5 | `Blueberry___healthy` | 1,502 | 2.77% |
| 6 | `Cherry_(including_sour)___Powdery_mildew` | 1,052 | 1.94% |
| 7 | `Cherry_(including_sour)___healthy` | 854 | 1.57% |
| 8 | `Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot` | 513 | 0.94% |
| 9 | `Corn_(maize)___Common_rust_` | 1,192 | 2.20% |
| 10 | `Corn_(maize)___Northern_Leaf_Blight` | 985 | 1.81% |
| 11 | `Corn_(maize)___healthy` | 1,162 | 2.14% |
| 12 | `Grape___Black_rot` | 1,180 | 2.17% |
| 13 | `Grape___Esca_(Black_Measles)` | 1,383 | 2.55% |
| 14 | `Grape___Leaf_blight_(Isariopsis_Leaf_Spot)` | 1,076 | 1.98% |
| 15 | `Grape___healthy` | 423 | 0.78% |
| 16 | `Orange___Haunglongbing_(Citrus_greening)` | 5,507 | 10.14% |
| 17 | `Peach___Bacterial_spot` | 2,297 | 4.23% |
| 18 | `Peach___healthy` | 360 | 0.66% |
| 19 | `Pepper,_bell___Bacterial_spot` | 997 | 1.84% |
| 20 | `Pepper,_bell___healthy` | 1,478 | 2.72% |
| 21 | `Potato___Early_blight` | 1,000 | 1.84% |
| 22 | `Potato___Late_blight` | 1,000 | 1.84% |
| 23 | `Potato___healthy` | 152 | 0.28% |
| 24 | `Raspberry___healthy` | 371 | 0.68% |
| 25 | `Soybean___healthy` | 5,090 | 9.37% |
| 26 | `Squash___Powdery_mildew` | 1,835 | 3.38% |
| 27 | `Strawberry___Leaf_scorch` | 1,109 | 2.04% |
| 28 | `Strawberry___healthy` | 456 | 0.84% |
| 29 | `Tomato___Bacterial_spot` | 2,127 | 3.92% |
| 30 | `Tomato___Early_blight` | 1,000 | 1.84% |
| 31 | `Tomato___Late_blight` | 1,909 | 3.52% |
| 32 | `Tomato___Leaf_Mold` | 952 | 1.75% |
| 33 | `Tomato___Septoria_leaf_spot` | 1,771 | 3.26% |
| 34 | `Tomato___Spider_mites Two-spotted_spider_mite` | 1,676 | 3.09% |
| 35 | `Tomato___Target_Spot` | 1,404 | 2.59% |
| 36 | `Tomato___Tomato_Yellow_Leaf_Curl_Virus` | 5,357 | 9.86% |
| 37 | `Tomato___Tomato_mosaic_virus` | 373 | 0.69% |
| 38 | `Tomato___healthy` | 1,591 | 2.93% |

---

## 3. Stratified Dataset Split (70 / 15 / 15)

Splitting was performed with fixed random seed `42` using `sklearn.model_selection.train_test_split` stratified per class:

- **Train Split (70%):** 37,998 images (69.97%)
- **Validation Split (15%):** 8,145 images (15.00%)
- **Test Split (15%):** 8,162 images (15.03%)
- **Total Images:** 54,305
- **Disjointness Verification:** Zero image overlap confirmed between splits ($\text{Train} \cap \text{Val} = \emptyset$, $\text{Train} \cap \text{Test} = \emptyset$, $\text{Val} \cap \text{Test} = \emptyset$).

---

## 4. Model Architectures & Training Regimes

### Model A: Custom 4-Block CNN
- **Input Dimensions:** $128 \times 128 \times 3$
- **Architecture:** 4 stacked Conv-BN-ReLU-MaxPool blocks (32, 64, 128, 256 filters with $3 \times 3$ kernels) $\rightarrow$ Global Average Pooling $\rightarrow$ Dense(256, ReLU) $\rightarrow$ Dropout(0.4) $\rightarrow$ Dense(38, Softmax).
- **Trainable Parameters:** 465,414
- **Optimizer & Schedule:** Adam ($\text{initial lr} = 10^{-3}$), `ReduceLROnPlateau(factor=0.5, patience=2)`, `EarlyStopping(patience=5, restore_best_weights=True)`.
- **Training Epochs:** 8 epochs (batch size 64).
- **Training Duration (CPU):** 13,166.2 seconds (~219.44 minutes / ~3.66 hours).
- **Best Validation Accuracy:** 82.75% (Validation Loss: 0.5823).
- **Artifact Path:** `models/crop_disease_cnn.keras`
- **Training Curves Plot:** `results/training_curves_cnn.png`

### Model B: MobileNetV2 Transfer Learning
- **Input Dimensions:** $224 \times 224 \times 3$
- **Backbone:** MobileNetV2 pre-trained on ImageNet with inverted residual bottlenecks.
- **Classification Head:** Global Average Pooling $\rightarrow$ Dropout(0.3) $\rightarrow$ Dense(38, Softmax).
- **Total Parameters:** 2,306,662
- **Training Procedure:**
  1. *Phase 1 (Frozen Backbone):* Feature extraction with backbone frozen, Adam ($\text{lr} = 10^{-3}$).
  2. *Phase 2 (Fine-Tuning):* Top 30 layers unfrozen, Adam ($\text{lr} = 10^{-4}$), ReduceLROnPlateau.
- **Training Duration (CPU):** 2,650.8 seconds (~44.18 minutes).
- **Best Validation Accuracy:** 91.72% (Validation Loss: 0.2652).
- **Artifact Path:** `models/crop_disease_mobilenetv2.keras`
- **Training Curves Plot:** `results/training_curves_mobilenetv2.png`

---

## 5. Quantitative Test Set Evaluation

Evaluation was performed exclusively on the holdout **Test Split (8,162 images)**. Every metric below is generated directly from `evaluate.py`.

### Final Metrics Comparison Table

| Metric | Custom CNN | MobileNetV2 | Advantage |
| :--- | :---: | :---: | :---: |
| **Test Accuracy** | **83.07%** | **91.51%** | **+8.44% (MobileNetV2)** |
| **Macro Precision** | 0.8568 | 0.9082 | +0.0514 |
| **Macro Recall** | 0.7401 | 0.8889 | +0.1488 |
| **Macro F1-Score** | 0.7635 | 0.8856 | +0.1221 |
| **Confidence Threshold** | 0.60 | 0.60 | Standardized |
| **Uncertain Fraction (< 0.60)** | 8.43% | 5.29% | -3.14% fewer ambiguous cases |
| **Accuracy on Confident (>= 0.60)** | **86.46%** | **94.19%** | **+7.73%** |
| **Model Parameters** | 465,414 | 2,306,662 | Custom CNN 4.96x smaller |
| **Model File Size (MB)** | 5.40 MB | 21.40 MB | Custom CNN 3.96x smaller |
| **Avg Inference Time (CPU)** | 113.66 ms | 170.37 ms | Custom CNN 1.50x faster |

---

## 6. Confusion Matrix & Error Analysis

- **Full Confusion Matrix Heatmaps:**
  - Custom CNN: `results/confusion_matrix_custom_cnn.png`
  - MobileNetV2: `results/confusion_matrix_mobilenetv2.png`
- **Full Text Classification Reports:**
  - Custom CNN: `results/classification_report_custom_cnn.txt`
  - MobileNetV2: `results/classification_report_mobilenetv2.txt`

### Top 10 Most-Confused Class Pairs

#### Custom CNN
1. `Tomato___Target_Spot` $\rightarrow$ `Tomato___healthy`: 115 misclassifications
2. `Soybean___healthy` $\rightarrow$ `Apple___healthy`: 82 misclassifications
3. `Tomato___Spider_mites Two-spotted_spider_mite` $\rightarrow$ `Tomato___healthy`: 71 misclassifications
4. `Corn_(maize)___Northern_Leaf_Blight` $\rightarrow$ `Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot`: 55 misclassifications
5. `Blueberry___healthy` $\rightarrow$ `Apple___healthy`: 51 misclassifications
6. `Grape___Black_rot` $\rightarrow$ `Grape___Esca_(Black_Measles)`: 46 misclassifications
7. `Grape___Black_rot` $\rightarrow$ `Grape___Leaf_blight_(Isariopsis_Leaf_Spot)`: 37 misclassifications
8. `Tomato___Target_Spot` $\rightarrow$ `Tomato___Spider_mites Two-spotted_spider_mite`: 34 misclassifications
9. `Tomato___Bacterial_spot` $\rightarrow$ `Peach___Bacterial_spot`: 30 misclassifications
10. `Tomato___Septoria_leaf_spot` $\rightarrow$ `Potato___Early_blight`: 28 misclassifications

#### MobileNetV2
1. `Tomato___Early_blight` $\rightarrow$ `Tomato___Septoria_leaf_spot`: 57 misclassifications
2. `Tomato___Late_blight` $\rightarrow$ `Tomato___Septoria_leaf_spot`: 57 misclassifications
3. `Tomato___Bacterial_spot` $\rightarrow$ `Tomato___Septoria_leaf_spot`: 50 misclassifications
4. `Tomato___Spider_mites Two-spotted_spider_mite` $\rightarrow$ `Tomato___Target_Spot`: 35 misclassifications
5. `Tomato___Early_blight` $\rightarrow$ `Tomato___Target_Spot`: 20 misclassifications
6. `Tomato___Spider_mites Two-spotted_spider_mite` $\rightarrow$ `Tomato___Tomato_mosaic_virus`: 20 misclassifications
7. `Corn_(maize)___Northern_Leaf_Blight` $\rightarrow$ `Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot`: 18 misclassifications
8. `Pepper,_bell___Bacterial_spot` $\rightarrow$ `Pepper,_bell___healthy`: 17 misclassifications
9. `Tomato___Late_blight` $\rightarrow$ `Tomato___Leaf_Mold`: 17 misclassifications
10. `Tomato___Spider_mites Two-spotted_spider_mite` $\rightarrow$ `Tomato___Tomato_Yellow_Leaf_Curl_Virus`: 17 misclassifications

*Key Insight:* MobileNetV2 significantly eliminates inter-species confusions (e.g., Soybean vs. Apple), confining nearly all remaining confusion to subtle intra-tomato foliar spot phenotypes (Early Blight vs. Septoria vs. Late Blight).

---

## 7. Weakest Classes by Recall

### Custom CNN
| Class | Test Recall | Test F1-Score | Support |
| :--- | :---: | :---: | :---: |
| `Potato___healthy` | 0.00% | 0.00% | 23 |
| `Tomato___Target_Spot` | 27.49% | 40.28% | 211 |
| `Tomato___Tomato_mosaic_virus` | 35.71% | 52.63% | 56 |
| `Raspberry___healthy` | 44.64% | 60.98% | 56 |
| `Apple___Cedar_apple_rust` | 50.00% | 66.67% | 42 |

### MobileNetV2
| Class | Test Recall | Test F1-Score | Support |
| :--- | :---: | :---: | :---: |
| `Potato___healthy` | 30.43% | 41.18% | 23 |
| `Tomato___Early_blight` | 32.00% | 46.60% | 150 |
| `Tomato___Late_blight` | 49.48% | 65.29% | 287 |
| `Tomato___Spider_mites Two-spotted_spider_mite` | 64.68% | 77.07% | 252 |
| `Potato___Late_blight` | 71.33% | 83.27% | 150 |

---

## 8. Explainable AI: Grad-CAM Saliency Maps

Grad-CAM (Gradient-weighted Class Activation Mapping) was generated using the final convolutional feature extractor layers (`Conv_1` for MobileNetV2 and `conv2d_3` for Custom CNN) to inspect what features the networks attend to:

- **Grad-CAM Visual Grids:**
  - Custom CNN (6 Correct vs 6 Incorrect): `results/gradcam_custom_cnn.png`
  - MobileNetV2 (6 Correct vs 6 Incorrect): `results/gradcam_mobilenetv2.png`

**Interpretability Findings:**
1. **Correct Detections:** The heatmap accurately localizes necrotic lesions, chlorotic halos, and fungal rust pustules on the leaf blade while ignoring background leaf edges and soil.
2. **Incorrect Detections:** Error cases frequently exhibit distributed, unfocused heatmaps over healthy leaf veins or diffuse lesions where symptom phenotypes overlap (such as early-stage Septoria spots mistaken for early blight).

---

## 9. Domain-Shift Evaluation (Real-World Field Photos)

- **Field Images Folder:** `data/field_test/`
- **Status:** Evaluated via `domain_shift.py`. The directory was verified empty as no external field photos were provided.
- **Reporting:** In accordance with task guidelines, the domain-shift evaluation was cleanly reported and skipped until field photos are placed into `data/field_test/<ClassName>/`.

---

## 10. Web Application & REST API Deployment

The web interface is configured in `config.py` to use the winning model (`models/crop_disease_mobilenetv2.keras`).

### REST API Endpoints

1. **`GET /health`**
   - Returns: `{"status": "ok"}` (HTTP 200)

2. **`POST /api/predict`**
   - Upload field: `image` (multipart/form-data)
   - Sample Response:
     ```json
     {
       "status": "ok",
       "crop": "Tomato",
       "condition": "Early blight",
       "healthy": false,
       "confidence": 0.8533,
       "uncertain": false,
       "advice": [
         "Remove and destroy badly infected leaves; do not compost them.",
         "Water at the base of the plant and avoid wetting the leaves late in the day.",
         "Improve air circulation by spacing plants and pruning; rotate crops each season.",
         "If the disease keeps spreading, ask the agricultural officer which registered fungicide to use.",
         "Remove the lower leaves that touch the soil; mulch the soil."
       ],
       "note": "This guidance is general. Confirm the diagnosis with a local agricultural officer before applying any chemical, and follow the label instructions.",
       "processing_ms": 107.5
     }
     ```

### Error Handling Verification
- Missing file payload: **HTTP 400 Bad Request**
- Unsupported file extension (`.exe`): **HTTP 415 Unsupported Media Type**
- Corrupted image stream: **HTTP 400 Bad Request**
- Payload exceeding limit (> 5 MB): **HTTP 413 Payload Too Large**

### User Interface Screenshots
- Upload Interface: `results/screenshots/01_upload_page.png`
- Healthy Diagnosis Result: `results/screenshots/02_result_healthy.png`
- Diseased Diagnosis Result: `results/screenshots/03_result_diseased.png`
- Low-Confidence / Uncertain Result: `results/screenshots/04_result_uncertain.png`

---

## 11. Artifact Index

All generated charts, models, and data artifacts are saved with consistent paths:

| Artifact | File Path |
| :--- | :--- |
| **Dataset Distribution Chart** | `results/class_distribution.png` |
| **Custom CNN Training Curves** | `results/training_curves_cnn.png` |
| **MobileNetV2 Training Curves** | `results/training_curves_mobilenetv2.png` |
| **Custom CNN Confusion Matrix** | `results/confusion_matrix_custom_cnn.png` |
| **MobileNetV2 Confusion Matrix** | `results/confusion_matrix_mobilenetv2.png` |
| **Custom CNN Grad-CAM Grid** | `results/gradcam_custom_cnn.png` |
| **MobileNetV2 Grad-CAM Grid** | `results/gradcam_mobilenetv2.png` |
| **Evaluation Metrics JSON** | `results/results.json` |
| **Custom CNN Trained Model** | `models/crop_disease_cnn.keras` |
| **MobileNetV2 Trained Model** | `models/crop_disease_mobilenetv2.keras` |
| **Class Labels Index** | `models/labels.json` |
| **UI Screenshots** | `results/screenshots/` |
