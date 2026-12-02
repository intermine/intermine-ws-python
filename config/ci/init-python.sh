#!/bin/bash

set -euo pipefail

if [ "$#" != "1" ]; then
   echo "Usage: $0 <workspace_dir> <python_executable>"
   exit 2
fi

WORKSPACE_DIR=$1
PYTHON=$2

${PYTHON} -m pip install --upgrade pip
${PYTHON} -m pip install -U setuptools
${PYTHON} -m pip install -r "${WORKSPACE_DIR}/requirements.txt"
