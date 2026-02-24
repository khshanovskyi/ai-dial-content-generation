import asyncio
from datetime import datetime
from pathlib import Path

from task._models.custom_content import Attachment
from task._utils.constants import API_KEY, DIAL_URL, DIAL_CHAT_COMPLETIONS_ENDPOINT
from task._utils.bucket_client import DialBucketClient
from task._utils.model_client import DialModelClient
from task._models.message import Message
from task._models.role import Role

class Size:
    """
    The size of the generated image.
    """
    square: str = '1024x1024'
    height_rectangle: str = '1024x1792'
    width_rectangle: str = '1792x1024'


class Style:
    """
    The style of the generated image. Must be one of vivid or natural.
     - Vivid causes the model to lean towards generating hyper-real and dramatic images.
     - Natural causes the model to produce more natural, less hyper-real looking images.
    """
    natural: str = "natural"
    vivid: str = "vivid"


class Quality:
    """
    The quality of the image that will be generated.
     - ‘hd’ creates images with finer details and greater consistency across the image.
    """
    standard: str = "standard"
    hd: str = "hd"

async def _save_images(attachments: list[Attachment]):
    if not attachments:
        print("No attachments found in response")
        return

    output_dir = Path(__file__).parent / "generated_images"
    output_dir.mkdir(exist_ok=True)

    async with DialBucketClient(api_key=API_KEY, base_url=DIAL_URL) as bucket_client:
        for index, attachment in enumerate(attachments, start=1):
            if not attachment.url:
                print(f"Skip attachment #{index}: no URL")
                continue

            image_bytes = await bucket_client.get_file(url=attachment.url)

            extension = ".png"
            if attachment.type == "image/jpeg":
                extension = ".jpg"
            elif attachment.type == "image/webp":
                extension = ".webp"

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_name = f"generated_{timestamp}_{index}{extension}"
            output_path = output_dir / output_name

            with open(output_path, "wb") as image_file:
                image_file.write(image_bytes)

            print(f"Saved image: {output_path}")


def start() -> None:
    prompt = "Sunny day on Bali"
    custom_fields = {
        "size": Size.square,
        "quality": Quality.hd,
        "style": Style.vivid,
    }

    models = ["dall-e-3"]

    for model in models:
        print(f"\n=== Generating with model: {model} ===")
        client = DialModelClient(
            endpoint=DIAL_CHAT_COMPLETIONS_ENDPOINT,
            deployment_name=model,
            api_key=API_KEY,
        )

        response = client.get_completion(
            messages=[Message(role=Role.USER, content=prompt)],
            custom_fields=custom_fields,
        )

        attachments = response.custom_content.attachments if response.custom_content else []
        asyncio.run(_save_images(attachments=attachments))


start()
