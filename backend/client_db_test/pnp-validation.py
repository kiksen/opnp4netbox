from pathlib import Path

from pydantic import ValidationError

from opnp4nb.helper.files import test_file_loader
from opnp4nb.models.pnp_models import PnpEnvelope

# XML-Datei zum Testen hier anpassen:
XML_FILE = Path("opnp4nb/example_data/response-cli-exec-errorMessage2.xml")
# XML_FILE = Path("opnp4nb/example_data/response-cli-exec-success.xml")

dict_data = test_file_loader(XML_FILE)

try:
    response = PnpEnvelope.model_validate(dict_data).root
    print("OK:", response)
except ValidationError as e:
    print("Validation error:")
    print(e)
