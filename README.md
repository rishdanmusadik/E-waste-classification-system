# Intelligent E-Waste Classification and Recycling Recommendation System

An academic full-stack AI project developed at SCMS School of Engineering and Technology. The application uses MobileNetV2 transfer learning to classify images of electronic waste and provides reference material information, an illustrative recovery value and recycling guidance.

## Features

- Image upload by file selection or drag and drop
- Ten e-waste image classes and model confidence
- A secondary ImageNet classifier and heuristic for screening some non-e-waste images
- Predefined material profiles and illustrative weighted reference values
- Recycling recommendations
- Registration, password-based login and optional Google OAuth
- SQLite storage and server-side session authentication

## Technology stack

| Layer | Technologies |
|---|---|
| Frontend | HTML, CSS, vanilla JavaScript |
| Backend | Python, Flask |
| Deep learning | TensorFlow, Keras, MobileNetV2, transfer learning |
| Database | SQLite |
| Authentication | Werkzeug password hashing, Flask sessions, Authlib (Google OAuth) |

## Model and evaluation

The supplied trained model has a MobileNetV2 feature extractor, global average pooling, a dense layer with 256 neurons, dropout of 0.4 and a ten-class softmax output. Its training script uses ImageNet weights, frozen backbone layers, 224 × 224 RGB images, batch size 32, Adam, categorical cross-entropy and 10 epochs per run. Training images are rescaled and augmented; validation and test images are rescaled separately.

Classes: Battery, Keyboard, Microwave, Mobile, Mouse, PCB, Player, Printer, Television and Washing Machine.

The script defines a held-out test evaluation. The test image count and achieved accuracy have not been independently verified and are not reported here. Prediction confidence is a model score, not measured test accuracy.

## Repository structure

```text
Backend/
  app.py
  database.py
  train_model.py
  ewaste_model.h5
  material_prices.py
  materials_data.py
Frontend/
  index.html
  login.html
  script.js
  login-script.js
  styles.css
  login-styles.css
.env.example
.gitignore
requirements.txt
README.md
```

The correction package assumes the unchanged trained model (`Backend/ewaste_model.h5`) is already present in the repository. The dataset, runtime database, uploaded images, virtual environment and real credentials are excluded.

## Run locally

Use a fresh checkout and a Python 3.11 or 3.12 virtual environment. From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe Backend/app.py
```

Open **http://127.0.0.1:5000/** in your browser. Register a local account and upload a JPEG or PNG image. Do not open HTML files directly or use VS Code Live Server; Flask now serves the frontend and API together. The existing saved classification model is used without retraining. Internet access may be required on first prediction to download the separate ImageNet model weights and class-label metadata.

### Optional Google sign-in

Email/password registration works without Google credentials. For Google sign-in, copy `.env.example` to `.env` in the repository root on your own machine, set a long random `FLASK_SECRET_KEY`, and supply newly issued Google OAuth web-client credentials. Register `http://127.0.0.1:5000/authorize/google` as the local authorized redirect URI. Do not commit `.env`. Rotate any credentials ever exposed in older source code.

If you have an older local SQLite database containing plaintext passwords, keep it offline as a private backup and start with a fresh database (register again). This version intentionally does not accept plaintext passwords or automatically link Google accounts to existing password accounts.

### Training (optional)

Training is not needed to run the demo. If you have a dataset you are authorized to use, arrange it as `dataset/train`, `dataset/val`, and `dataset/test`, each containing the ten exact class folders. Then run `python Backend/train_model.py` in the configured environment. It writes a separate retrained model file rather than replacing the supplied model.

## Limitations and security

- Academic prototype for local use, not a production-ready public web service. Public deployment needs HTTPS, rate limiting, email verification/account recovery, security review and deployment-specific configuration.
- Material composition and reference prices are hardcoded examples; neither device-specific material quantity nor live market rates are measured. Some materials have no prices and the Player class has no reference composition, so that result has no value estimate.
- The image classifier and secondary object-screening heuristic are not validated non-e-waste detection systems. False classifications are possible.
- No automatic device-condition or environmental savings measurements are implemented.
- Dataset origin/license and test metrics require verification before further distribution or claims. Only publish the model and code with appropriate permissions.
- This cleanup preserves the saved model and training preprocessing (division by 255). MobileNetV2's standard preprocessing differs, so any future training changes should be evaluated separately.
- Local password hashes, session cookies, request origin checks and image decoding/size validation replace insecure demo behavior. Uploads are processed in memory rather than stored.

## Project team

**Department of Computer Science & Engineering (Data Science) — Batch 2023–2027** 
SCMS School of Engineering and Technology

- Nandana Prakash
- Rayyan Fathima
- Rishdan Musadik
- Mohamed Sanad Sabeer

**Project guides:** Mrs. Anu Joseph and Mrs. Binu John.

Academic project (CDD 324). No open-source license is granted by this README; obtain team/institution permission and verify model/dataset distribution rights before making the repository public.
