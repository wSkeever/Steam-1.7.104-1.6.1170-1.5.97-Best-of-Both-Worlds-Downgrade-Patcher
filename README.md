To package the 1.7 to 1.6 downgrader,
-
```
cd to_16
pyinstaller --onefile --noconsole --icon=icon.ico --add-binary "7z.exe;." --add-binary "skyrim_1_7_104_to_1_6_1170_patch.bsdiff;." --add-binary "Skyrim_1_7_104_to_1_6_1170_patcher_checksums.txt;." --add-binary "SkyrimSELauncher_1_7_104_to_1_6_1170_patch.bsdiff;." --add-binary "Skyrim - Shaders_1_7_104_to_1_6_1170_patch.bsdiff;." --add-binary "list_of_ae_files.txt;." Skyrim_1_7_104_to_1_6_1170_patcher.py
```

To package the 1.7 to 1.5 downgrader
-
```
cd to_15
pyinstaller --onefile --noconsole --icon=icon.ico --add-binary "7z.exe;." --add-binary "skyrim_1_7_104_to_1_5_97_patch.bsdiff;." --add-binary "bink2w64_to_binkw64_patch.bsdiff;." --add-binary "steam_api64_1_7_104_to_1_5_97_patch.bsdiff;." --add-binary "Skyrim_1_7_104_to_1_5_97_patcher_checksums.txt;." --add-binary "list_of_ae_files.txt;." --add-binary "controlmap.txt;." --add-binary "SkyrimSELauncher_1_7_104_to_1_5_97_patch.bsdiff;." --add-binary "Skyrim - Shaders_1_7_104_to_1_6_1170_patch.bsdiff;." Skyrim_1_7_104_to_1_5_97_patcher.py
```
