// LimitFables: a daily calculus puzzle built around the classic slips.
// Built on FablesCore: this file supplies the settings, the puzzle renderer and the checker.

(function () {
  const LETTERS = ['A', 'B', 'C', 'D'];

  function el(tag, attrs, ...children) {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v == null || v === false) continue;
      if (k === 'class') node.className = v;
      else if (k === 'onclick') node.addEventListener('click', v);
      else if (k === 'disabled') node.disabled = true;
      else node.setAttribute(k, v);
    }
    for (const c of children.flat()) if (c != null && c !== false) node.append(c);
    return node;
  }

  function render(puzzle, area, play) {
    area.append(
      el('p', { class: 'li-prompt' }, puzzle.prompt),
      el('ul', { class: 'li-options', 'aria-label': 'Four choices' }, puzzle.choices.map((text, i) => {
        const tried = play.answers.includes(i);
        const reveal = play.done && i === puzzle.answer;
        return el('li', {}, el('button', {
          type: 'button',
          class: ['li-option', reveal && 'is-answer', tried && !reveal && 'tried'].filter(Boolean).join(' '),
          disabled: play.done || tried,
          'aria-label': `Choice ${LETTERS[i]}: ${text}${reveal ? ', the answer' : tried ? ', already tried' : ''}`,
          onclick: () => play.submit(i),
        }, el('span', { class: 'li-letter', 'aria-hidden': 'true' }, LETTERS[i]), el('span', { class: 'li-text' }, text)));
      })));
  }

  Fables.start({
    game: {
      id: 'limitfables',
      name: 'LimitFables',
      tagline: 'Limits, derivatives, integrals and the classic slips',
      icon: 'icons/icon.svg',
      color: '#991b1b',
      colorDark: '#fca5a5',
      year: 2026,
      maxAttempts: 2,
      url: 'https://collegeville.github.io/LimitFables/',
      feedbackUrl: 'https://github.com/Collegeville/LimitFables/issues/new?title=Puzzle%20{id}%20({serial})', // problem reports, from every puzzle
      version: window.LIMITFABLES_BANK.version, // stamped by the publish; none when opened from disk
      conceptLabels: {
        limits: 'Limits',
        derivatives: 'Derivatives',
        integrals: 'Integrals',
        applications: 'Applications',
        series: 'Series',
        mixed: 'Mixed',
      },
      help: `
        <h2>How to play</h2>
        <p>Each day brings one calculus question with four choices. One is right. Each of the other three is exactly what a classic slip gives: the chain rule's missing factor, the forgotten + C, 0/0 taken as an answer, a series summed that never settles.</p>
        <p>You get two tries. Afterwards you see why the right answer is right, which slip led to each wrong choice, and a one-line moral. Every answer was worked out twice, once by hand-written rules and once by a computer algebra system.</p>
        <p>Puzzles use real numbers unless they say otherwise, and √ always means the principal (non-negative) root.</p>
        <p>LimitFables is part of the Fables family of games, which keep people sharp at the skills AI now does quickly, so they can still judge its work.</p>`,
      about: `
        <h2>Why these puzzles</h2>
        <p>LimitFables is a daily calculus puzzle. Each one is built around a slip that students and working scientists make all the time, and the wrong choices are exactly what those slips produce.</p>
        <h2>Why now</h2>
        <p>AI tools and computer algebra will differentiate and integrate anything you give them, instantly. Knowing whether the answer is plausible, and catching the dropped factor or the missing constant, is still your job.</p>
        <h2>What you'll learn</h2>
        <ol>
          <li><strong>Limits:</strong> 0/0 means "look closer", and a limit needs both sides to agree.</li>
          <li><strong>Derivatives:</strong> the power, chain, product and quotient rules, and the factors they add.</li>
          <li><strong>Integrals:</strong> the + C, reversing the power rule, and minding the bounds and the sign of the area.</li>
          <li><strong>Applications:</strong> slopes, speeds, areas, related rates and the best value of something.</li>
          <li><strong>Series:</strong> when an endless sum has a value, and when it doesn't.</li>
        </ol>`,
    },

    bank: window.LIMITFABLES_BANK,
    render,
    check(puzzle, answer) {
      return answer === puzzle.answer ? { correct: true, mark: 'hit' } : { correct: false, mark: 'miss' };
    },
  });
})();
