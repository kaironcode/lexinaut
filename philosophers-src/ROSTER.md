# Philosophers 041–100: plan and working notes

Done: 041 ibn-khaldun, 042 wang-yangming, 043 montaigne, 044 bacon, 045 hobbes, 046 descartes, 047 pascal, 048 spinoza,
049 locke, 050 leibniz, 051 berkeley, 052 montesquieu, 053 voltaire, 054 hume, 055 rousseau, 056 smith.

Remaining (id, group):
057 kant (enlightenment), 058 burke (enlightenment), 059 bentham (enlightenment), 060 wollstonecraft (enlightenment),
061 hegel (nineteenth), 062 schopenhauer (nineteenth), 063 comte (nineteenth), 064 mill (nineteenth),
065 kierkegaard (existential), 066 marx (nineteenth), 067 peirce (pragmatist), 068 james (pragmatist),
069 nietzsche (existential), 070 frege (analytic), 071 husserl (continental), 072 bergson (continental),
073 dewey (pragmatist), 074 du-bois (nineteenth), 075 nishida (continental), 076 russell (analytic),
077 heidegger (continental), 078 wittgenstein (analytic), 079 carnap (analytic), 080 popper (analytic),
081 sartre (existential), 082 arendt (continental), 083 levinas (continental), 084 beauvoir (existential),
085 quine (analytic), 086 merleau-ponty (continental), 087 weil (continental), 088 camus (existential),
089 anscombe (analytic), 090 rawls (analytic), 091 kuhn (analytic), 092 fanon (continental),
093 foucault (continental), 094 habermas (continental), 095 derrida (continental), 096 nozick (analytic),
097 kripke (analytic), 098 parfit (analytic), 099 singer (analytic), 100 nussbaum (analytic)

Workflow: write NNN-id.yaml, `python3 philosophers-src/build.py` to check, `amend.py FILE CONCEPT FIELD TEXT` to lengthen,
`build.py --write` to add to assets/philosophers-*.js, bump CACHE in sw.js, commit, push.
Minimum words: overview 220, prompt 110, meaning 170, interpretations 120, context 85, contrast 85.
Prompt and title must not contain any giveaway. Quote YAML strings containing ": " or starting with a quote.
Check the group ids exist in the app: greek chinese hellenistic late-antique indian islamic jewish scholastic early-modern
enlightenment nineteenth existential pragmatist continental analytic.
