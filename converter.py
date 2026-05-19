from PIL import Image
import io


def png_to_jpg_bytes(png_path: str) -> bytes:
    with Image.open(png_path) as img:
        if img.mode in ('RGBA', 'LA', 'P'):
            img = img.convert('RGB')
        buffer = io.BytesIO()
        img.save(buffer, format='JPEG', quality=90)
        return buffer.getvalue()
