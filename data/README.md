# Data

This project uses the **UrbanNav-HK-Medium-Urban-1** recording from the public [UrbanNav dataset](https://github.com/IPNL-POLYU/UrbanNavDataset) by the Intelligent Positioning and Navigation Laboratory, The Hong Kong Polytechnic University. The raw files aren't stored in this repository. Download them with:

```bash
python scripts/download_data.py
```

## What gets downloaded

```
data/UrbanNavDataset/                              public UrbanNav repository (README + calibration)
└── UrbanNav-HK-Medium-Urban-1/
    ├── extrinsic.yaml                             sensor lever arms and rotations
    ├── xsens_imu_param.yaml                       IMU noise parameters
    ├── xsense_imu_medium_urban1.csv               Xsens MTi-10 IMU, 400 Hz
    ├── UrbanNav_TST_GT_raw.txt                    NovAtel SPAN-CPT ground truth
    ├── gnss_rinex.zip
    └── gnss_rinex/
        ├── UrbanNav-HK-Medium-Urban-1.ublox.f9p.splitter.obs   u-blox ZED-F9P observations (main input)
        ├── …                                          other receivers' RINEX files
        └── BRDC00IGS_R_20211370000_01D_MN.rnx         IGS multi-GNSS broadcast ephemeris
```

## How each source is used

| Source | Role |
| --- | --- |
| u-blox ZED-F9P RINEX (1 Hz) | GPS L1C/L2L and Galileo E1/E5b pseudorange and Doppler. These are the main input to the factor graph. |
| Xsens MTi-10 IMU (400 Hz) | Angular rate and specific force, preintegrated between GNSS epochs. Rotated +90° from ROS Forward-Left-Up to the ground truth's Right-Forward-Up frame. |
| NovAtel SPAN-CPT | Centimetre-level reference trajectory, used **only for scoring**, never as a model input. |
| IGS broadcast ephemeris (2021, day 137) | Satellite positions and velocities, with Klobuchar, Saastamoinen and Sagnac corrections. |
| `extrinsic.yaml` | GNSS antenna lever arm, `[0.0, 0.86, −0.45]` m in the body frame. |

The recording is 786 s long, in Tsim Sha Tsui, Hong Kong, with 13,437 pseudorange/Doppler observations and 10–25 satellites per epoch. The jamming (180–300 s) and spoofing (460–600 s) windows are **simulated in the notebook** (Block 6). They are not part of the downloaded data.

## License and citation

UrbanNav is released under the MIT License by the UrbanNav contributors. If you use it, please cite:

- Hsu, L-T., Huang, F., Ng, H-F., Zhang, G., Zhong, Y., Bai, X., & Wen, W. (2023). *Hong Kong UrbanNav: An open-source multisensory dataset for benchmarking urban navigation algorithms.* NAVIGATION, 70(4). https://doi.org/10.33012/navi.602
- Hsu, L-T., Kubo, N., Wen, W., Chen, W., Liu, Z., Suzuki, T., & Meguro, J. (2021). *UrbanNav: An open-sourced multisensory dataset for benchmarking positioning algorithms designed for urban areas.* ION GNSS+ 2021, pp. 226–256. https://doi.org/10.33012/2021.17895
