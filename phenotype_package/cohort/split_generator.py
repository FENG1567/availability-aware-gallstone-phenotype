#!/usr/bin/env python3
"""Patient-grouped deterministic split generator. Supply a private salt at runtime."""
import hashlib
def assign(local_patient_id, salt, cuts=(0.6,0.8)):
    if not salt: raise ValueError("A private salt is required")
    x=int(hashlib.sha256((salt+"|"+str(local_patient_id)).encode()).hexdigest()[:16],16)/16**16
    return "dev" if x<cuts[0] else ("tune" if x<cuts[1] else "test")
