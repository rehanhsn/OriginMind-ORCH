// Guide chapters follow the seven numbered places on the globe.
const chapters=['12-routing','32-capacity','06-teams','31-review','05-benchmarks','08-memory','11-repair'];
// Keep the original names as search terms.
const features=[
  ['Task routing','Choosing a path',
    'How much help does a task need? OriginMind reads the request and picks a way to handle it.',
    'Try adding one word to a game hint. “Press J to jump” can go straight through. “Press J twice to jump” takes a longer path so a second check can catch the extra step.',
    [
      ['Game hints','A clear hint can pass as written. If the action is missing, the writer gets a chance to fix it. If the keys conflict, a reviewer takes a look.'],
      ['Portfolio pages','Ask for an introduction and project cards. The work goes to a small team that can split the writing and design between them.'],
      ['User lists','Ask the demo to test its user list. It checks what the two sides agreed to send, then runs the app to see what actually arrives.']
    ],[1,3,6]],
  ['Parallel delegation','Sharing the work',
    'One agent can ask others to help. When two jobs can start independently, the team can work on both at once.',
    'A student wants a portfolio. One writer plans the introduction while a designer works on the project cards. The designer asks two more people for help. One plans the layout. The other checks whether someone can use the page with a keyboard.',
    [
      ['Who does what','The layout advice covers the title, the student’s own contribution and a demo link. The keyboard advice covers the order of links and how to see which one is selected.'],
      ['What has to wait','The designer needs both sets of notes before combining them. The lead then adds the introduction and turns the pieces into one plan.'],
      ['Why two can match four','In a timed demo with a small delay added to each task, only two jobs could run together. Giving the team four workers saved no extra time.']
    ],[0,2,5]],
  ['Call budgets','Setting limits',
    'Each time an agent is asked to do a job, it uses one turn. OriginMind checks how many turns are left before asking for more help.',
    'Give the portfolio team twelve turns and it uses seven. Give it five and it finishes in four. The project request stays the same. What changes is who does the work.',
    [
      ['Room for help','With twelve turns available, the designer asks one helper about layout and another about keyboard use. The designer then combines their answers.'],
      ['A smaller team','With five turns available, the designer handles both questions directly. The lead still gets time to bring the plan together.'],
      ['When to stop','The writing demo also limits how often a draft can be revised. If the writer keeps returning the same answer, the loop stops and leaves the issue open.']
    ],[1,3]],
  ['Evidence-based review','Finding the mistake',
    'A useful reviewer can point to the exact word that caused trouble and explain how to change it.',
    '“Press J or K to jump.” The sentence sounds fine, but the game only uses J. An early reviewer looked at how the sentence ended and let it pass. The new reviewer catches the word “or.”',
    [
      ['Read the goal','The player needs one key for one action. Giving them a second key makes them guess which one works.'],
      ['Show the problem','The reviewer points to “or” and asks for one clear instruction. Now the writer knows what to remove.'],
      ['Check the new draft','The writer returns “Press J to jump.” The team checks that version too. If the run ends before the rewrite, the suggestion stays unconfirmed.']
    ],[0,2,4]],
  ['Independent verification','A second check',
    'Even when a reviewer says yes, a separate rule can still catch a mistake. It checks the answer against what the task asked for.',
    'The player wants to mark a target. The draft says “Press F twice to mark target.” A reviewer approves it. The game only needs one press. Can you spot the word that slipped through?',
    [
      ['One extra word','“Twice” changes what the player does. The key and the action are right, so it is easy to miss.'],
      ['Compare the instruction','The check compares the hint with the allowed wording for this task. The extra press fails that check, and the writer gets another turn.'],
      ['Try again','“Press F to mark target.” passes. Of the four approaches in this scripted example, only the one with the separate check removed “twice.”']
    ],[3,6,5]],
  ['Project memory','Remembering decisions',
    'A new team can pick up where the last one left off. It can reuse an earlier answer when the job and the audience still match.',
    'A student makes a portfolio for recruiters. Later, a different writer takes over the introduction. The student never repeats who the readers are. The project remembers.',
    [
      ['Save the audience','The first writer suggests leading with a useful skill. The team saves that advice along with the decision to write for recruiters.'],
      ['Hand over the work','A new writer gets the same introduction task and can reuse the earlier advice. A contact page is a new task, so it gets a fresh answer.'],
      ['Change the readers','Switch the audience to classmates. The old advice stays in the saved version, but the new introduction can focus on a course and a topic to explore together.']
    ],[1,4,6]],
  ['API repair','Fixing a missing list',
    'An app asks for a list of people. The server says the request worked, but the screen is empty. Where did the names go?',
    'The screen looks for a list named “users.” The server sends it under “items.” There is a second clue too. The list puts user 10 before user 2. Three checks fail, but only two things need fixing.',
    [
      ['Test the screen first','Give the screen a sample answer with the right name. It shows both people. That tells the team the screen already knows how to read the list.'],
      ['Follow the clues','One helper changes the name on the server to “users.” Another fixes the order so user 2 comes before user 10. They can make both changes at once.'],
      ['Run all six checks','The team starts with fresh data and repeats every check, even the ones that passed before. This time the screen receives both people in the right order.']
    ],[0,4,5]]
].map(([alias,name,summary,example,topics,links],i)=>({
  alias,name,summary,example,topics,links,id:String(i+1).padStart(2,'0'),chapter:chapters[i]
}));
