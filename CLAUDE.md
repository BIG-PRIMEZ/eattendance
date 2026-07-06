# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Django-based electronic attendance system with facial recognition. Lecturers log in, manage courses and students, enroll student faces, and take attendance via a webcam using face recognition. Single Django app (`attendance`) on top of the `eattendance` project package.

- **Backend**: Django 4.2.7, SQLite
- **Face Recognition**: `face-recognition` (dlib) + OpenCV
- **Auth**: custom user model `attendance.Lecturer` (extends `AbstractUser`)

## Setup and Dependencies (uv)

Dependencies are managed by **uv** via `pyproject.toml` + `uv.lock`. Python is pinned to 3.12 (`.python-version`, `requires-python = "==3.12.*"`).

```bash
uv sync                 # create .venv and install exactly what's in uv.lock
```

First `uv sync` compiles **dlib** from source (~3 min); `cmake` is provided as a build dependency via `[tool.uv.extra-build-dependencies]`. Run everything through uv (no manual venv activation needed):

```bash
uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py runserver
```

Dependency gotchas baked into `pyproject.toml` (don't undo these):
- **`setuptools>=70,<81`** — `face_recognition_models` imports `pkg_resources` at load; Python 3.12 venvs omit setuptools, and setuptools ≥81 removed `pkg_resources` entirely. Both bounds are load-bearing.
- **`scikit-learn` + `mediapipe` are required, not optional** — `attendance/views.py` imports `utils_enhanced` at module top, so the whole app fails to import without them.
- Add a dep with `uv add <pkg>`; the legacy `requirements.txt` (UTF-16, hardcoded Windows dlib wheel) and `requirements-macos.txt` are superseded — ignore them.

## Management Commands

```bash
uv run python manage.py improve_recognition --regenerate  # rebuild face encodings for enrolled students
uv run python manage.py improve_recognition --test        # report recognition quality per student
uv run python manage.py collectstatic
uv run python manage.py test attendance                   # NOTE: attendance/tests.py is empty — no real tests exist
```

## Architecture

### Request flow
`eattendance/urls.py` mounts everything from `attendance/urls.py` at `/`. The root path `''` is the **login page** (not a dashboard). All feature URLs — dashboard, courses, sessions, students, face enrollment, reports, analytics — are declared in `attendance/urls.py`; use it as the index to find the view for any page. Views live in a single ~1700-line `attendance/views.py`.

### Models (`attendance/models.py`)
- **Lecturer** — custom `AUTH_USER_MODEL`; adds employee_id, department, phone_number, profile_picture.
- **Course** — level, semester, lecturer FK.
- **Student** — face recognition fields: `face_encoding` (primary) + `additional_face_encodings` (JSON list, up to `MAX_FACE_ENCODINGS_PER_STUDENT`), `face_enrolled` flag, `face_image`.
- **Session** — a class sitting; attendance is taken against it.
- **Attendance** — per-student record with confidence score.
- **FaceRecognitionLog** — logs recognition attempts; stores images under `recognition_attempts/`.

### Face recognition layers
Two parallel implementations — most features have a base and an "enhanced" variant, wired through separate URLs/views:
- **`attendance/utils.py`** — `ImageProcessor`, `FaceRecognitionService`, `FaceQualityAssessor`. Pure `face_recognition` + OpenCV. Always importable.
- **`attendance/utils_enhanced.py`** — `AdvancedFaceRecognitionService`, ensemble voting, cosine similarity, face alignment. **Hard-imports sklearn + mediapipe**, and `views.py` imports it at module top — so these are required for the app to boot at all, not just for the `*_enhanced` routes.

### Media layout (`media/`)
`student_faces/`, `lecturer_photos/`, `recognition_attempts/`. `MEDIA_ROOT/student_faces` and `logs/` are auto-created on settings load. Media is served by Django only when `DEBUG=True` (`eattendance/urls.py`).

## Face Recognition Configuration (`eattendance/settings.py`)

The settings file is heavily face-recognition-specific and has important quirks:

- **Values are redefined, then overridden by the `if DEBUG:` block at the bottom.** Earlier `FACE_RECOGNITION_*` assignments (e.g. tolerance 0.5 → 0.45, cnn model) are shadowed. With `DEBUG=True` the *effective* settings are: `detection_model='hog'`, `num_jitters=5`, `MIN_CONFIDENCE_THRESHOLD=70`. Production (`DEBUG=False`) switches to `cnn`, 20 jitters, threshold 80. Read the bottom block, not the top, to know what actually runs.
- `settings.py` **prints to stdout on every load** (banner with target accuracy / model / threshold).
- `FACE_DATA_ENCRYPTION = True` and related flags are **declarations only** — there is no encryption implementation in the code. Don't assume face encodings are encrypted at rest.
- Config for tuning: tolerance, `QUALITY_WEIGHTS` (must sum to 1.0), `ENSEMBLE_VOTING_THRESHOLD`, `AB_TEST_GROUPS`, `FEATURE_FLAGS`, `ACCURACY_TARGETS` (90% recognition rate target).
- `SECRET_KEY` is hardcoded; TZ is `Africa/Lagos`.

## Repo Notes
- Stray files `=6.0` (a pip log) and the Windows-only `requirements.txt` are checked in — leave them unless asked; don't run `pip install -r requirements.txt`.
- `python-decouple` is installed but settings currently hardcode values rather than reading `.env`.
