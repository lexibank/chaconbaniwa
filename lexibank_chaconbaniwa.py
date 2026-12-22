import pathlib
import dataclasses
from edictor.wordlist import fetch_wordlist
from pylexibank import Dataset as BaseDataset
from pylexibank import progressbar as pb
from pylexibank import Language, Lexeme, Concept
from lingpy import Wordlist
from pylexibank import FormSpec
from clldutils.misc import slug
from collections import defaultdict
from typing import Optional

def unmerge(sequence):
    out = []
    for tok in sequence:
        out += tok.split('.')
    return out

@dataclasses.dataclass
class CustomConcept(Concept):
    Number: Optional[int] = None
    #Portuguese: Optional[str] = None

@dataclasses.dataclass
class CustomLexeme(Lexeme):
    Alignment: Optional[str] = None
    Cogid: Optional[int] = None
    Comment: Optional[str] = None
    Source: Optional[str] = None
    Concepticon_id: Optional[int] = None
    Concepticon_gloss: Optional[str] = None

class Dataset(BaseDataset):
    dir = pathlib.Path(__file__).parent
    id = "chaconbaniwa"
    form_spec = FormSpec(separators=";,~/", replacements=[(" ", "_")])
    writer_options = dict(keep_languages=False, keep_parameters=False)
    concept_class = CustomConcept
    lexeme_class = CustomLexeme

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
                #Portuguese=CustomConcept.Portuguese,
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
        wl = Wordlist(str(self.raw_dir.joinpath("raw_alignment.tsv")))
        
       

        # add data
        for (
            _,
            #number,
            alignment,
            doculect,
            concept,
            concepticon_id,
            concepticon_gloss,
            value,
            form,
            tokens,
            cognacy,
            note,
            source,
            _

        ) in pb(
            # column names without caps
            wl.iter_rows(
                #"id",
                "alignment",
                "doculect",
                "concept",
                "concepticon_id",
                "concepticon_gloss",
                "value",
                "form",
                "tokens",
                "cogid",
                "note",
                "source",
                "concepticon_gloss"
            ),
            desc="cldfify"
        ):
        
            if doculect in languages:

                lex = args.writer.add_form_with_segments(
                    #ID=number,
                    Language_ID=languages[doculect],
                    Parameter_ID=concepts[concept],
                    Value=value,
                    Alignment=" ".join(alignment),
                    Form=form,
                    Segments=unmerge(tokens),
                    Comment=note,
                    Source=source,
                    Cogid=cognacy,
                    Concepticon_id=concepticon_id,
                    Concepticon_gloss=concepticon_gloss,
                )

                args.writer.add_cognate(
                    lexeme=lex,
                    Cognateset_ID=cognacy,
                    Alignment=alignment,
                    Alignment_Method="false",
                    Alignment_Source="expert"
                )
                

# cldfbench lexibank.makecldf lexibank_chaconbaniwa.py --clts-version=v2.3.0 --concepticon-version=v3.5.0 --glottolog-version=v5.4
#cldfbench lexibank.init_profile lexibank_chaconbaniwa.py --clts-version=v2.3.0
#cldfbench lexibank.makecldf lexibank_chaconbaniwa.py --clts-version=v2.3.0 --glottolog-version=v5.4 --concepticon-version=v3.5.0
#edictor wordlist --dataset=cldf/cldf-metadata.json --name=chaconbaniwa --sqlite --addon="parameters_concepticon_id:CONCEPTICON_ID","parameters_concepticon_gloss:CONCEPTICON_GLOSS","cognates_Cognateset_ID:COGID","Source:SOURCE"
#edictor wordlist --dataset=cldf/cldf-metadata.json --name=chaconbaniwa --sqlite --addon="cogid_cognateset_id:cogid","source:source","concept_concepticon_gloss:concepticon_gloss","concept_concepticon_id:concepticon_id"
#edictor wordlist --dataset=cldf/cldf-metadata.json --name=chaconbaniwa --sqlite --addon="cogid:cogid","source:source","concept_concepticon_gloss:concepticon_gloss","concept_concepticon_id:concepticon_id","comment:note"