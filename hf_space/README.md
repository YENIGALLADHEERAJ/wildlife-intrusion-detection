---
title: Wildfence wildlife detection
emoji: 🦉
colorFrom: blue
colorTo: green
sdk: gradio
sdk_version: 6.33.1
python_version: "3.12.12"
app_file: app.py
pinned: false
short_description: Find wild animals in a photo or short video
---

The upload box on the [Wildfence website](https://yenigalladheeraj.github.io/wildlife-intrusion-detection/)
uses this app. It runs the pretrained SpeciesNet model (with MegaDetector) and
returns boxes, animal names and warnings.

Uploaded files are processed here and removed after about half an hour. This is a
course demo, not a safety system.

Code: https://github.com/YENIGALLADHEERAJ/wildlife-intrusion-detection
