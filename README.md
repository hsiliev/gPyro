# gPyro

A GTK 4 desktop application written in Python with PyGObject.

## Requirements

On Debian, Ubuntu or Linux Mint:

```sh
sudo apt install python3-gi gir1.2-gtk-4.0
```

## Run

```sh
PYTHONPATH=src python3 -m gpyro
```

## Test

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Burning engine

Burning is done by [pyro](https://github.com/hsiliev/pyro), a separate program,
so a crash of the window does not stop a burn. `gpyro.engine.Engine` runs it and
delivers its events on the GLib main loop. Put `pyro` on `PATH` or set `PYRO` to
it:

```sh
git clone git@github.com:hsiliev/pyro.git && cd pyro && go build ./cmd/pyro
```

The window does not offer burning yet.

## Install

```sh
python3 -m venv --system-site-packages .venv
.venv/bin/pip install .
.venv/bin/gpyro
```
