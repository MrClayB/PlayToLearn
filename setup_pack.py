"""Make a local PlayToLearn data pack from two user-supplied FireRed ROMs."""
import contextlib
import io
import os
from pathlib import Path
import runpy
import shutil
import sys
import tempfile
import threading
from zipfile import ZIP_DEFLATED, ZipFile

# In the packaged Windows app these directories are extracted beside the script.
ROOT = Path(__file__).resolve().parent
SCRIPTS = {
    "firered-korean": ("kstrings.py", "kalign.py", "build_data.py", "ko_words.py"),
    "emerald-french": ("frames.py",),
}


def validate_roms(korean, usa):
    signature = bytes.fromhex("3d 72 00 3b c8 37 48 3c d8 38 ab ff")
    for path, is_korean in ((korean, True), (usa, False)):
        label = "Korean FireRed fan translation (USA v1.1 base)" if is_korean else "unpatched USA FireRed (v1.0 or v1.1)"
        if path.stat().st_size == 16 * 1024 * 1024:
            with path.open("rb") as stream:
                stream.seek(0xac)
                header = stream.read(17)
                stream.seek(0xa373ac)
                patched = stream.read(12) == signature
            if header[:4] == b"BPRE" and header[-1] in ((1,) if is_korean else (0, 1)) and patched == is_korean:
                continue
        raise ValueError(f"{path.name} is not {label}. Select the uncompressed .gba file.")


def make_pack(korean, usa, output):
    korean, usa, output = (Path(path).resolve() for path in (korean, usa, output))
    validate_roms(korean, usa)
    if output in (korean, usa):
        raise ValueError("Choose a different path for the data pack.")
    with tempfile.TemporaryDirectory(prefix="playtolearn-") as temporary:
        work = Path(temporary)
        for folder in SCRIPTS:
            shutil.copytree(ROOT / folder, work / folder, ignore=shutil.ignore_patterns(
                "*.pkl", "*.so", "*.sh", "*.yaml", "__pycache__"))
        environment = {"PLAYTOLEARN_KOREAN_ROM": str(korean), "PLAYTOLEARN_USA_ROM": str(usa)}
        saved_env = {name: os.environ.get(name) for name in environment}
        saved_cwd, saved_path, saved_args = Path.cwd(), sys.path[:], sys.argv[:]
        modules = {"rom", "krom", "english", "tables"}
        saved_modules = {name: sys.modules.pop(name) for name in modules if name in sys.modules}
        try:
            os.environ.update(environment)
            for folder, scripts in SCRIPTS.items():
                here = work / folder
                os.chdir(here)
                sys.path[:] = [str(here), *saved_path]
                for name in scripts:
                    script = here / name
                    sys.argv[:] = [str(script)]
                    with contextlib.redirect_stdout(io.StringIO()):
                        runpy.run_path(str(script), run_name="__main__")
        finally:
            os.chdir(saved_cwd)
            sys.path[:] = saved_path
            sys.argv[:] = saved_args
            for name in modules:
                sys.modules.pop(name, None)
            sys.modules.update(saved_modules)
            for name, value in saved_env.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value
        with tempfile.NamedTemporaryFile(dir=output.parent, suffix=".tmp", delete=False) as handle:
            pending = Path(handle.name)
        try:
            data = work / "dual-screen-app" / "assets" / "firered"
            with ZipFile(pending, "w", ZIP_DEFLATED) as pack:
                for name in ("lines.txt", "words.txt", "frames.png"):
                    pack.write(data / name, "firered/" + name)
            pending.replace(output)
        finally:
            pending.unlink(missing_ok=True)


def wizard():
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    root = tk.Tk()
    root.title("PlayToLearn Setup")
    root.resizable(False, False)
    form = ttk.Frame(root, padding=24)
    form.grid()
    ttk.Label(form, text="Make your FireRed data pack", font=("Segoe UI", 17, "bold")).grid(
        row=0, columnspan=2, sticky="w", pady=(0, 12))
    paths = [tk.StringVar(), tk.StringVar()]
    for row, (label, path) in enumerate(zip(("Korean FireRed ROM", "USA FireRed ROM"), paths), 1):
        ttk.Label(form, text=label).grid(row=row * 2 - 1, columnspan=2, sticky="w")
        ttk.Entry(form, textvariable=path, width=57).grid(row=row * 2, column=0, padx=(0, 8), pady=(4, 10))

        def browse(target=path, title=label):
            choice = filedialog.askopenfilename(title="Select your " + title,
                                                filetypes=[("Game Boy Advance ROM", "*.gba")])
            if choice:
                target.set(choice)

        ttk.Button(form, text="Browse…", command=browse).grid(row=row * 2, column=1, pady=(4, 10))

    status = tk.StringVar(value="Your ROM files stay on your PC.")
    ttk.Label(form, textvariable=status, wraplength=460).grid(row=5, columnspan=2, sticky="w", pady=(0, 10))

    def create():
        sources = [value.get().strip() for value in paths]
        if not all(sources):
            messagebox.showerror("Choose both ROMs", "Select the Korean and USA FireRed .gba files.")
            return
        output = filedialog.asksaveasfilename(title="Save your data pack", initialfile="PlayToLearn-Data.zip",
                                              defaultextension=".zip", filetypes=[("Data pack", "*.zip")])
        if not output:
            return
        button.config(state="disabled")
        status.set("Creating your data pack. This can take a minute or two.")

        def generate():
            error = None
            try:
                make_pack(*sources, output)
            except Exception as exc:
                error = str(exc) or type(exc).__name__
            root.after(0, finish, error)

        def finish(error):
            button.config(state="normal")
            if error:
                status.set("Check your ROM files and try again.")
                messagebox.showerror("Could not make the data pack", error)
            else:
                status.set("Data pack ready. Copy it to your Thor and tap Import data pack in PlayToLearn.")
                messagebox.showinfo("Data pack ready", "Copy this file to your Thor:\n\n" + output)

        threading.Thread(target=generate, daemon=True).start()

    button = ttk.Button(form, text="Create data pack…", command=create)
    button.grid(row=6, columnspan=2, sticky="w")
    root.mainloop()


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "--create":
        make_pack(*sys.argv[2:])
    else:
        wizard()
