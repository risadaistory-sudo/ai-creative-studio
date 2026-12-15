
import os
import uuid
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from mcp.server.fastmcp import FastMCP
from starlette.routing import Route
from starlette.responses import FileResponse, JSONResponse

# Configuration
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", "output"))
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

PUBLIC_URL = os.getenv("PUBLIC_BASE_URL", "").rstrip("/")

mcp = FastMCP(
    "AI Creative Studio",
    instructions="""
    You are a professional graphic designer.
    Understand user instructions and create designs.
    Use available tools automatically.
    Return the final file link.
    Never claim success unless the file exists.
    """
)


def get_font(size):
    font_path = (
        "/usr/share/fonts/truetype/noto/"
        "NotoSansBengali-Bold.ttf"
    )
    try:
        return ImageFont.truetype(font_path, size)
    except OSError:
        return ImageFont.load_default()


@mcp.tool()
def create_poster(
    title: str,
    subtitle: str = "AI Creative Studio",
    width: int = 1280,
    height: int = 720
) -> str:
    """Create a professional poster or YouTube thumbnail."""

    width = max(320, min(width, 1920))
    height = max(320, min(height, 1920))

    image = Image.new("RGB", (width, height), "#101b3d")
    draw = ImageDraw.Draw(image)

    draw.rounded_rectangle(
        (25, 25, width - 25, height - 25),
        radius=35,
        fill="#1e3a8a",
        outline="#60a5fa",
        width=5
    )

    draw.ellipse(
        (width - 300, -100, width + 100, 300),
        fill="#2563eb"
    )

    draw.multiline_text(
        (75, height // 2 - 80),
        title[:200],
        font=get_font(60),
        fill="white",
        spacing=15
    )

    draw.text(
        (80, height - 120),
        subtitle[:150],
        font=get_font(30),
        fill="#bfdbfe"
    )

    filename = f"poster_{uuid.uuid4().hex[:10]}.png"
    filepath = OUTPUT_DIR / filename
    image.save(filepath, "PNG")

    if not filepath.exists():
        raise RuntimeError("Poster creation failed")

    if PUBLIC_URL:
        return f"Poster created: {PUBLIC_URL}/files/{filename}"

    return f"Poster created: {filename}"


async def serve_file(request):
    filename = request.path_params["filename"]

    if "/" in filename or "\\" in filename:
        return JSONResponse({"error": "Invalid filename"}, status_code=400)

    filepath = OUTPUT_DIR / filename

    if not filepath.is_file():
        return JSONResponse({"error": "File not found"}, status_code=404)

    return FileResponse(filepath)


async def health(request):
    return JSONResponse({"status": "ok"})


app = mcp.streamable_http_app()

app.routes.append(
    Route("/files/{filename}", serve_file)
)

app.routes.append(
    Route("/health", health)
)
