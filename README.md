# Smart Agricultural Disease Prediction System

A local-first, web-based plant leaf disease prediction application built with **Flask**, **TensorFlow/Keras (MobileNetV2)**, **SQLite**, **Open-Meteo**, and **ReportLab** for final-year BCA submission.

## Features (Planned Across Stages)
- Upload plant leaf images (`.jpg`, `.jpeg`, `.png`) with validation and preview
- Local MobileNetV2 AI disease prediction on PlantVillage crops (Tomato, Potato, Grape, Corn)
- Disease symptoms, causes, prevention, and general management guidance
- Live weather information and separated agricultural advisories via Open-Meteo
- Local SQLite prediction history (view & delete)
- Downloadable PDF prediction reports via ReportLab

## Python Environment Setup
Using a short virtual environment path (`C:\agri_venv`) avoids Windows 260-character path limit errors during TensorFlow installation and prevents OneDrive from syncing large package files:

```powershell
python -m venv C:\agri_venv
C:\agri_venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
for data set download from the kaggle : plantvillage
