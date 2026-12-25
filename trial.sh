export YOLO_OFFLINE=true YOLO_CONFIG_DIR=/tmp/ww-study-yolo MPLCONFIGDIR=/tmp/ww-study-mpl OMP_NUM_THREADS=4
~/Final-Year-Project-PDK/.venv_v2/bin/python -u trial.py "$@" > trial-repeat.log 2>&1
