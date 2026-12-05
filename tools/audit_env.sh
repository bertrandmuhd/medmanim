#!/usr/bin/env bash
# Environment audit for the manim-studio pipeline. Prints markdown. Never prints secrets.
echo "# Environment audit"; echo; echo "Generated: $(date '+%Y-%m-%d %H:%M %Z')"; echo
echo '```'
echo "## OS";  uname -srmo; grep PRETTY_NAME /etc/os-release
echo "## CPU"; lscpu | grep -E "Model name|^CPU\(s\)|Architecture"
echo "## RAM"; free -h
echo "## GPU"; (command -v nvidia-smi >/dev/null && nvidia-smi -L) || echo "no NVIDIA GPU / nvidia-smi absent"; ls /dev/dri 2>/dev/null || echo "no /dev/dri (no GPU rendering; Manim Cairo renderer is CPU-only anyway)"
echo "## Disk"; df -h .
echo "## Python"; /usr/bin/python3 --version; uv --version; ls ~/.local/share/uv/python 2>/dev/null
echo "## venv"; .venv/bin/python --version
echo "## Tools"; gcc --version | head -1; git --version; ffmpeg -version | head -1; ffprobe -version | head -1
echo "## Libraries (pkg-config)"; for p in cairo pango pangocairo; do echo "$p $(pkg-config --modversion $p)"; done
echo "## TeX"; latex --version | head -1; dvisvgm --version
echo "## Fonts used"; fc-list | grep -E "IBMPlexSans-(Regular|Medium|SemiBold)|IBMPlexMono-Regular" | cut -d: -f1
echo "## Key python packages"; .venv/bin/python -c "import manim,numpy,scipy,PIL,google.genai,soundfile,pyloudnorm,cairo,manimpango;print('manim',manim.__version__);print('numpy',numpy.__version__);print('scipy',scipy.__version__);print('pillow',PIL.__version__);print('google-genai',google.genai.__version__);print('soundfile',soundfile.__version__);print('pyloudnorm',pyloudnorm.__version__ if hasattr(pyloudnorm,'__version__') else 'installed');print('pycairo',cairo.version);print('manimpango',manimpango.__version__)"
echo "## Gemini env vars present (names only)"; env | grep -oE "^GEMINI_API_KEY[_0-9]*" | sort
echo '```'
