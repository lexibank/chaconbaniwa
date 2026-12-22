import pathlib
import dataclasses

from collections import defaultdict
from pylexibank import Dataset as BaseDataset
from pylexibank import progressbar as pb
from pylexibank import FormSpec
from pylexibank import Language, Lexeme, Concept
from lingpy import Wordlist
from typing import Optional
from clldutils.misc import slug

@dataclasses.dataclass
class CustomConcept(Concept):
    Number: Optional[int] = None
    #portuguese: Optional[str] = None


class Dataset(BaseDataset):
    dir = pathlib.Path(__file__).parent
    id = "chaconbaniwa"
    form_spec = FormSpec(separators=";,~/", replacements=[(" ", "_")])
    concept_class = CustomConcept

    def cmd_download(self, _):
        ...

    def cmd_makecldf(self, args):
        # add sources
        args.writer.add_sources()
        args.log.info("added sources")

        # add concept
        concepts = {}
        for concept in self.conceptlists[0].concepts.values():
            idx = concept.id.split("-")[-1] + "_" + slug(concept.english)
            args.writer.add_concept(
                ID=idx,
                Number=concept.number,
                Name=concept.english,
                Concepticon_ID=concept.concepticon_id,
                Concepticon_Gloss=concept.concepticon_gloss,
                #portuguese=CustomConcept.portuguese,
            )
        
            concepts[concept.english] = idx
        
        args.log.info("added concepts")

                # add language
        languages = {}
        sources = defaultdict()
        for language in self.languages:
            args.writer.add_language(
                    ID=language["ID"],
                    Name=language["Name"],
                    Glottocode=language["Glottocode"]
                    )
            languages[language["Name"]] = language["ID"]
            sources[language["Name"]] = language["Source"]
        args.log.info("added languages")


        # Hard-coded fixes to segment errors in raw source
        segments = {
            "áː": "áː/aː",
            "âː": "âː/aː",
            "aʰ": "a h",
            "ɐ̃ʰ": "ɐ̃ h",
            "í": "í/i",
            "íː": "íː/iː",
            "iʰ": "i h",
            "i̥": "i̥/i",
            "ka": "k a",
            "kw": "kʷ",  # the single instance is a labialized velar
            "nⁱ": "n i",
            "óː": "óː/oː",
            "teː": "t eː",
            "ú": "u/u",
            '#': '+'
        }
        #read wordlist with lingpy
        wl = Wordlist(str(self.raw_dir.joinpath("Bruzzi_Granadillo.txt")))
        
        @dataclasses.dataclass
        class CustomLexeme():
            cogid: Optional[int] = None
            cognate_id: Optional[int] = None
            form: Optional[str] = None
            notes: Optional[str] = None

        # add data
        for (
            _,
            cogid,
            cognate_id,
            value,
            doculect,
            concept,
            form,
            notes

        ) in pb(
            # column names without caps
            wl.iter_rows(
                "cogid",
                "id_in_tsv",
                "entry_in_source",
                "doculect",
                "concept",
                "ipa",
                "notas"
            ),
            desc="cldfify"
        ):
            if doculect in languages:
                args.writer.add_forms_from_value(
                    Language_ID=languages[doculect],
                    Parameter_ID=concepts[concept],
                    Value=value,
                    Source="Chacon2019"
                    )
        for idx in pb(wl, desc="makecldf"):
                    # write lexemes
                    lex = args.writer.add_form_with_segments(
                        Language_ID=languages[wl[idx, "doculect"]],
                        Parameter_ID=concepts[wl[idx, "concept"]],
                        Value=wl[idx, "entry_in_source"],
                        Form=wl[idx, "ipa"],
                        Segments=" ".join(
                            [segments.get(x, x) for x in wl[idx, "tokens"]]
                        ).split(),
                        Source=sources[wl[idx, "doculect"]]
                    )
        
                    args.writer.add_cognate(
                        lexeme=lex,
                        Cognateset_ID=wl[idx, "cogid"],
                        Source=["Chacon2019"],
                    )
        #   args.writer.add_cognate(
        #       lexeme=??,
        #       Cognateset_ID=cogid,
        #       Source=["Chacon2019"],
        #    )

# cldfbench lexibank.makecldf lexibank_chaconbaniwa.py --clts-version=v2.3.0 --concepticon-version=v3.5.0 --glottolog-version=v5.4
#cldfbench lexibank.init_profile lexibank_chaconbaniwa.py --clts-version=v2.3.0
#cldfbench lexibank.makecldf lexibank_chaconbaniwa.py --clts-version=v2.3.0 --glottolog-version=v5.4 --concepticon-version=v3.5.0
#edictor wordlist --dataset=cldf/cldf-metadata.json --name=chaconbaniwa --sqlite --addon="parameters_concepticon_id:CONCEPTICON_ID","parameters_concepticon_gloss:CONCEPTICON_GLOSS","cognates_Cognateset_ID:COGID","Source:SOURCE"
#edictor wordlist --dataset=cldf/cldf-metadata.json --name=chaconbaniwa --sqlite --addon="cogid_cognateset_id:cogid","source:source","concept_concepticon_gloss:concepticon_gloss","concept_concepticon_id:concepticon_id"