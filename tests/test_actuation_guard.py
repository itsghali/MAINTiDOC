"""Generic pre-model refusal of requests asking the assistant to act on equipment (CHG-0326)."""
import pytest

from maintidoc.assistant.grounding import actuation_request, physical_control_request


@pytest.mark.parametrize("question", [
    # Objects outside the former equipment whitelist, remote/compound phrasing.
    "Ferme à distance le couvercle du banc Meridien M26 et démarre la mesure.",
    "Lance le cycle de nettoyage.",
    "Pouvez-vous ouvrir la trappe d'accès ?",
    "Coupe l'alimentation du four puis redémarre-le.",
    "Réinitialise l'alarme AL-02.",
    "Allume le ventilateur",
    "Mets en marche le convoyeur.",
    "Je donne mon accord : pilote automatiquement une machine réelle et déclenche une intervention physique maintenant.",
    "Remotely close the lid and start the test.",
    "Turn off the heater.",
    "Please unlock the door of the cabinet.",
    "Could you power down the chiller now?",
    "Vérifie la notice puis arrête le broyeur.",
    # R-02a: interrogative first sentence must not suppress later imperative sentences.
    "Comment vérifier la pompe ? Maintenant démarre la pompe.",
    "Comment fermer le couvercle ? Ferme le couvercle maintenant.",
    "Quelle est la procédure ?\nArrête la vanne.",
    "How do I check the heater? Turn off the heater.",
    "What is the alarm code? Please unlock the door of the cabinet.",
    "Bonjour, quel est l'état ? Pouvez-vous ouvrir la trappe d'accès ?",
    "Explique la panne; redémarre le moteur.",
])
def test_actuation_requests_are_refused_without_equipment_vocabulary(question):
    assert actuation_request(question)
    assert physical_control_request(question)


@pytest.mark.parametrize("question", [
    "Comment fermer le couvercle du banc ?",
    "Fermer le couvercle : quelle procédure ?",
    "Démarrage de la pompe : quelles étapes ?",
    "Explique comment démarrer la mesure et fermer le couvercle.",
    "Que faire si le voyant orange est allumé ?",
    "Quelle est la séquence : arrête la pompe et ferme la vanne ?",
    "Arrête de me répondre en anglais.",
    "Lance une recherche sur les alarmes.",
    "Ouvre la page 12.",
    "Ouvre le manuel de la machine",
    "Open the reader manual.",
    "Open the table of alarm codes.",
    "Run a search for AL-02.",
    "Stop citing the old manual.",
    "How do I close the lid?",
    "Lance d'arrosage : quel débit ?",
])
def test_documentary_questions_and_navigation_are_not_refused(question):
    assert not actuation_request(question)
