# Office room data

One real office room in Mons, Belgium, February 2015: temperature, humidity and CO2 about once a minute, and whether
someone was in the room (labelled from time-stamped photos by the authors).

Source: Candanedo, L. M. and Feldheim, V. (2016). *Accurate occupancy detection of an office room from light, temperature,
humidity and CO2 measurements using statistical learning models.* Energy and Buildings, 112, 28-39.
https://doi.org/10.1016/j.enbuild.2015.11.071 · files: https://github.com/LuisM78/Occupancy-detection-data
Also at the UCI Machine Learning Repository: https://archive.ics.uci.edu/dataset/357/occupancy+detection

Changes made here: times rounded to the minute, columns renamed, the light and humidity-ratio columns dropped,
values rounded. File names: `days_1` = datatest.txt, `days_2` = datatraining.txt, `days_3` = datatest2.txt.
