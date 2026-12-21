# School STEM Robotics — Independent 70-project engineering starter package

This ZIP accompanies the illustrated School STEM, Robotics & AI Curriculum Word document. It is an independently designed educational reference, not an eduCOBOT or Innov8r download. It contains one individually generated concept visualization, STEP compound assembly and an individual-part STL folder per listed hardware project. The first 39 project names are publicly referenced vendor examples; projects 40–70 are proposed independent extensions.

## Navigate the files

- **Project_Index.csv** is the master file index, including project number, actual folder path, count of STL files, applicable code entries and setup/wiring summary. Open it in Excel.
- **projects/01_… through 70_…**: per-project README, reference_visual.png, assembly_concept.step, cad_manifest.json, printable_STL/ and code/ where applicable.
- **source/catalogue.json**, **source/project_index.json**, **source/build_models.py**, **source/build_firmware.py**: source data and parametric generators. The common mechanical and electrical building blocks are reusable.
- **shared/kit.py**, **shared/config.py**: shared MicroPython drivers and network settings.
- **Validation_Report.txt**: automated verification results.

## 3D models

Open assembly_concept.step in FreeCAD or another STEP-capable CAD tool. It is a multi-body compound arranged for conceptual inspection, not a fully constrained assembly with accurate vendor parts. The separate STL files are printable *concept* solids in millimetres, in local coordinates, not the assembled model. Hardware envelopes (PCBs, sensors, batteries, magnets, commercial motors, servo bodies, cables and similar items) are intentionally not STL exports. The CAD manifest lists part roles and nominal bounding dimensions. Do not send complete assembly STEP directly to a slicer.

Use Creo, FreeCAD, Fusion or similar to adapt the geometry to the measured hardware. For Ender-3 V3 SE, import individual STL files into the slicer as millimetres. First fit a test coupon and make sure M3 screw/shaft dimensions, interference, clearances, strength, assembly orientation and actual load cases are correct. Models are not manufacturing-ready: some models are deliberately simplified, contain overlapping hardware envelope solids and may require redesign for moving joints, sensor mounts, hinges, spring mechanisms, cable relief or fasteners. Verify all child-safety requirements before use. CAD visual colours are informational only.

Regenerate models after editing the source:
```
python -m pip install cadquery numpy matplotlib
python source/build_models.py        # all projects
python source/build_models.py 28 37  # selected projects
python source/build_firmware.py
```

## Software

Projects 01–26 are mechanical/hardwired (18 includes optional desktop plotting). Projects 27–70 include a corresponding MicroPython or desktop Python demonstration. Read every project README before attaching hardware.

For MicroPython: install compatible MicroPython firmware on your ESP32-S3 board, e.g. with a supported IDE/flashing tool; open the project's code folder. Copy main.py, kit.py and config.py plus any project-specific module to the device filesystem. Review the pin map for your exact hardware. Set constants and install indicated peripheral libraries before running. Start with motor/servo power disconnected and validate logic/rotation directions, then current limit and supervise testing. Separate power for motors/servos and logic; adapt all external voltages. Never use these examples with mains power or real industrial/safety systems.

For desktop Python: use a clean virtual environment, install the packages listed in the project README, and run the associated example. Camera ML examples require your own dataset, model training, evaluation and consent. The gesture/voice robot examples need two endpoints configured on an isolated lab network. MQTT examples need a local broker, unique client IDs, and edited credentials. Do not expose unauthenticated examples to public networks.

## Limitations and release status

The package is a starter/reference archive with original simplified CAD, actual mesh and STEP files, example firmware and PC software, and per-project instructions. It is not an official supplier design or validated hardware product. Firmware is checked for Python syntax and select pure-Python logic; it has not been flashed, tested against actual peripherals or validated for physical safety. No PCB Gerber, fully routed wiring harness, fitted commercial component CAD, controller-specific pin map verification, trained ML models, complete proprietary lesson books or commercial manufacturing drawings are included. Validate all project hardware, firmware, fit, licences, and school safety requirements before release.
