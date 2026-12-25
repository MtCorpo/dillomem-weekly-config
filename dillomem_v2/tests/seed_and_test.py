import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
import schema

schema.init_db(test=True)
admin = schema.register_user("rec.global2@gmail.com", role="admin", has_pump=True, test=True)
u1 = schema.register_user("tester1@example.com", role="client", has_pump=False, test=True)
u2 = schema.register_user("tester2@example.com", role="client", has_pump=True, test=True)

m1 = schema.publish_meme(u1["id"], "Testowy Mem Dillo", "gallery://test1.jpg", "meme", "gallery", True, test=True)
schema.vote_meme(u2["id"], m1["id"], 1, test=True)
schema.add_comment(m1["id"], u2["id"], "Sztos mem!", test=True)
schema.send_meme_to_user(u1["id"], u2["id"], m1["id"], "Łap mema", test=True)

top = schema.top_public_gallery(5, test=True)
prof = schema.public_profile(u1["id"], test=True)
assert "email" not in prof, "Dane osobowe (email) nie mogą wyciekać w profilu publicznym!"
print("TEST DB OK | TOP MEMES:", len(top), "| PUBLIC NICK:", prof["meme_nick"], "| PUMP:", prof["pump_action_url"])
