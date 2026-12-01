# scipy-notebook уже содержит JupyterLab, pandas и matplotlib.
FROM quay.io/jupyter/scipy-notebook:2025-10-20

USER root
RUN pip install --no-cache-dir 'clickhouse-connect>=0.8,<1'
USER jovyan

# Корень JupyterLab и рабочий каталог для nbconvert.
WORKDIR /home/jovyan/work
