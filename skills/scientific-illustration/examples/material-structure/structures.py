"""The structures the examples draw, each with a reference from an independent database.
The SMILES is what we typed; the InChIKey is what the database says. verify.py compares them."""
# molecule: name -> (SMILES, InChIKey from PubChem)
MOLECULES = {
    "dopamine": ("NCCc1ccc(O)c(O)c1", "VYFYYTLLBUKUHU-UHFFFAOYSA-N"),  # CID 681
}
# polymer: name -> (repeat unit with two * ends, InChIKeys of the monomers it condenses from)
POLYMERS = {
    "polyimide-pmda-oda": (
        "*N1C(=O)c2cc3C(=O)N(c4ccc(Oc5ccc(*)cc5)cc4)C(=O)c3cc2C1=O",
        {"ANSXAPJVJOKRDJ-UHFFFAOYSA-N",    # pyromellitic dianhydride, CID 6966
         "HLBLWEWZXPIGSM-UHFFFAOYSA-N"}),  # 4,4'-oxydianiline, CID 7579
}
