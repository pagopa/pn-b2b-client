"""Generate Capacity Data. Only aggregate counts may appear in Actions logs."""
import os
from pathlib import Path
import sys

from google.auth.exceptions import GoogleAuthError
from jsonschema import ValidationError
from requests.exceptions import RequestException
from yaml import YAMLError

from tools.release_recap.schedule import read_credentials, read_rows
from .capacity import generate, manifest_index
from .drive import ACCOUNT, CheckFailed, publish_data


def main():
    stage = 'credenziali'
    try:
        account = read_credentials()
        if account.get('client_email') != ACCOUNT:
            raise CheckFailed('Il secret non corrisponde al service account previsto.')
        stage = 'manifest SEND e INTEROP'
        index = manifest_index(Path(__file__).resolve().parents[3] / 'releases')
        stage = 'lettura della scheda Allocazione risorse'
        rows = read_rows()
        stage = 'generazione calendario'
        data = generate(rows, index, os.getenv('GITHUB_RUN_ID', 'local'))
        coverage = data['coverage']
        print(f"Periodo {coverage['requested_from']} – {coverage['requested_to']}. "
              f"Contributor {len(data['contributors'])}, attività {len(data['work_items'])}, "
              f"avvisi {len(data['warnings'])}.")
        if not coverage['complete']:
            print(f"::warning::Copertura incompleta. Date mancanti {len(coverage['missing_dates'])}.")
        stage = 'validazione e verifica Drive'
        publish_data(account, data, os.getenv('PUBLISH_CAPACITY') == 'true')
    except CheckFailed as error:
        sys.exit(str(error))
    except ValidationError as error:
        sys.exit(f'Contratto JSON non valido durante {stage}. Vincolo {error.validator}.')
    except (ValueError, KeyError, TypeError, AttributeError, OSError, YAMLError, GoogleAuthError, RequestException):
        sys.exit(f'Errore durante {stage}. Verificare configurazione e sorgenti.')


if __name__ == '__main__':
    main()
