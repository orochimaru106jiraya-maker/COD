# Aurora command reference

Find commands you can run with `/help`. Its query field searches command names, descriptions and categories. Set the page number to continue. Prefix examples use the default `!`. Quote multiword prefix arguments unless the argument consumes the rest of the message.

Use `/fun`, `/reaction` and `/emote` for entertainment slash commands. Leaderboard administration uses `/scores`. Each prefix name below is available directly.

## Activity

| Prefix syntax and slash path | Action | Required member permission |
| --- | --- | --- |
| !leaderboard · choose a slash subcommand | Show the all-time message ranking. | server member |
| !leaderboard add &lt;member&gt; &lt;messages&gt; &lt;voice_seconds&gt; · /scores add | Credit manual activity to a member in this channel. | manage guild |
| !leaderboard alltimemessages [number=1] · /leaderboard alltimemessages | Rank members by alltime msg. | server member |
| !leaderboard alltimevoice [number=1] · /leaderboard alltimevoice | Rank members by alltime voice. | server member |
| !leaderboard cdm [number=1] · /leaderboard cdm | Rank channels by daily msg. | server member |
| !leaderboard channel [number=1] · /leaderboard channel | Rank channels by alltime msg. | server member |
| !leaderboard cm [number=1] · /leaderboard cm | Rank channels by monthly msg. | server member |
| !leaderboard cwm [number=1] · /leaderboard cwm | Rank channels by weekly msg. | server member |
| !leaderboard dailymessages [number=1] · /leaderboard dailymessages | Rank members by daily msg. | server member |
| !leaderboard dailyvoice [number=1] · /leaderboard dailyvoice | Rank members by daily voice. | server member |
| !leaderboard ignore &lt;target_id&gt; · /scores ignore | Exclude a member, role or channel from future scoring. | manage guild |
| !leaderboard ignored [number=1] · /scores ignored | List activity exclusions. | manage guild |
| !leaderboard info · /scores info | Show scoring rules and reporting timezone. | server member |
| !leaderboard invited [member] [number=1] · /leaderboard invited | List manually verified invite relationships. | server member |
| !leaderboard inviter [member] · /leaderboard inviter | Look up a verified inviter. | server member |
| !leaderboard invites [number=1] · /leaderboard invites | Rank uses of currently visible invitations by creator. | server member |
| !leaderboard monthlymessages [number=1] · /leaderboard monthlymessages | Rank members by monthly msg. | server member |
| !leaderboard monthlyvoice [number=1] · /leaderboard monthlyvoice | Rank members by monthly voice. | server member |
| !leaderboard remove &lt;member&gt; &lt;messages&gt; &lt;voice_seconds&gt; · /scores remove | Debit manual activity in the current reporting period. | manage guild |
| !leaderboard reset · /scores reset | Clear this server's message and voice scores after confirmation. | manage guild |
| !leaderboard setup &lt;channel&gt; [timezone=Asia/Kolkata] [exclude_afk=True] [exclude_deaf=True] · /scores setup | Set daily report channel, reporting timezone and voice filters. | manage guild |
| !leaderboard stats [member] · /leaderboard stats | Show all-time messages and eligible voice seconds. | server member |
| !leaderboard testannouncement · /scores testannouncement | Send a ranking to the configured announcement channel. | manage guild |
| !leaderboard unignore &lt;target_id&gt; · /scores unignore | Resume scoring for a member, role or channel. | manage guild |
| !leaderboard vc [number=1] · /leaderboard vc | Rank members by alltime voice. | server member |
| !leaderboard weeklymessages [number=1] · /leaderboard weeklymessages | Rank members by weekly msg. | server member |
| !leaderboard weeklyvoice [number=1] · /leaderboard weeklyvoice | Rank members by weekly voice. | server member |
| !liveleaderboard · /liveleaderboard show | Show live leaderboard configuration. | server member |
| !liveleaderboard channel &lt;channel&gt; · /liveleaderboard channel | Move future live updates to another channel. | manage guild |
| !liveleaderboard config · /liveleaderboard config | Inspect the live board destination and refresh interval. | server member |
| !liveleaderboard reset · /liveleaderboard reset | Disable scheduled live updates. | manage guild |
| !liveleaderboard setup &lt;channel&gt; [minutes=5] · /liveleaderboard setup | Publish a periodically refreshed leaderboard. | manage guild |
| !scores · choose a slash subcommand | Configure activity scoring and announcements. | manage guild |
| !scores add &lt;member&gt; &lt;messages&gt; &lt;voice_seconds&gt; · /scores add | Credit manual activity to a member in this channel. | manage guild |
| !scores attribute &lt;member&gt; &lt;inviter&gt; · /scores attribute | Record a moderator-verified invite attribution. | manage guild |
| !scores ignore &lt;target_id&gt; · /scores ignore | Exclude a member, role or channel from future scoring. | manage guild |
| !scores ignored [number=1] · /scores ignored | List activity exclusions. | manage guild |
| !scores info · /scores info | Show scoring rules and reporting timezone. | server member |
| !scores remove &lt;member&gt; &lt;messages&gt; &lt;voice_seconds&gt; · /scores remove | Debit manual activity in the current reporting period. | manage guild |
| !scores reset · /scores reset | Clear this server's message and voice scores after confirmation. | manage guild |
| !scores setup &lt;channel&gt; [timezone=Asia/Kolkata] [exclude_afk=True] [exclude_deaf=True] · /scores setup | Set daily report channel, reporting timezone and voice filters. | manage guild |
| !scores testannouncement · /scores testannouncement | Send a ranking to the configured announcement channel. | manage guild |
| !scores unignore &lt;target_id&gt; · /scores unignore | Resume scoring for a member, role or channel. | manage guild |

## Backup

| Prefix syntax and slash path | Action | Required member permission |
| --- | --- | --- |
| !backup · /backup about | Capture or recover supported server configuration. | server owner |
| !backup create · /backup create | Snapshot supported roles, channels, overwrites and settings. | server owner |
| !backup delete &lt;ident&gt; · /backup delete | Delete a stored backup after confirmation. | server owner |
| !backup export &lt;ident&gt; · /backup export | Download a private JSON configuration backup. | server owner |
| !backup import &lt;file (upload a file)&gt; · /backup import | Validate and store an uploaded backup. | server owner |
| !backup info &lt;ident&gt; · /backup info | Show origin, object counts and digest. | server owner |
| !backup list [number=1] · /backup list | List stored backups. | server owner |
| !backup load &lt;ident&gt; · /backup load | Confirm and recover missing supported objects. | server owner |
| !backup preview &lt;ident&gt; · /backup preview | Preview recovery without applying it. | server owner |
| !backup stats · /backup stats | Show stored snapshot count and size. | server owner |
| !backup transfer &lt;ident&gt; &lt;destination_id&gt; · /backup transfer | Copy a backup to another server you own. | server owner |
| !backup verify &lt;ident&gt; · /backup verify | Verify the stored schema and checksum. | server owner |

## Community

| Prefix syntax and slash path | Action | Required member permission |
| --- | --- | --- |
| !allbirthdays [number=1] · /allbirthdays | List public birthdays throughout the year. | server member |
| !birthday [member] · /birthday | Look up your birthday or a member's public birthday. | server member |
| !birthdayconfig · /birthdayconfig | Show birthday announcement settings. | server member |
| !birthdayimage [url] · /birthdayimage | Set an HTTPS birthday image, or omit it to clear. | manage guild |
| !birthdayinfo · /birthdayinfo | Show your saved month/day and visibility privately. | server member |
| !birthdaymsg &lt;message&gt; · /birthdaymsg | Set birthday text with an optional {user} placeholder. | manage guild |
| !birthdayping &lt;enabled&gt; · /birthdayping | Toggle mentioning the birthday member. | manage guild |
| !birthdaysetup &lt;channel&gt; [timezone=Asia/Kolkata] [color=7295EC] [role] · /birthdaysetup | Set the announcement destination, timezone, hex color and optional role. | manage guild |
| !birthdaytitle &lt;title&gt; · /birthdaytitle | Set the announcement title. | manage guild |
| !friend · /friend | Request the configured friend role. | server member |
| !girl · /girl | Request the configured girl role. | server member |
| !guest · /guest | Request the configured guest role. | server member |
| !listbirthdays &lt;month&gt; [number=1] · /listbirthdays | List public birthdays in a month. | server member |
| !removebirthday · /removebirthday | Remove your birthday from this server. | server member |
| !resetbirthday &lt;member&gt; · /resetbirthday | Remove one member's birthday after confirmation. | manage guild |
| !setbirthday &lt;month&gt; &lt;day&gt; [public=False] · /setbirthday | Save your month and day. Only public birthdays are announced. | server member |
| !setup · choose a slash subcommand | Configure community role requests and their panel. | manage roles |
| !setup config · /setup config | Show configured role mappings and approval modes. | manage roles |
| !setup create &lt;channel&gt; · /setup create | Publish a persistent role request panel. | manage roles |
| !setup delete &lt;kind&gt; · /setup delete | Disable one role request category. | manage roles |
| !setup design &lt;kind&gt; &lt;name&gt; &lt;color&gt; · /setup design | Create a named, colored community role with manual approval. | manage roles |
| !setup friend &lt;role&gt; [automatic=False] · /setup friend | Configure the friend role and approval policy. | manage roles |
| !setup girl &lt;role&gt; [automatic=False] · /setup girl | Configure the girl role and approval policy. | manage roles |
| !setup guest &lt;role&gt; [automatic=False] · /setup guest | Configure the guest role and approval policy. | manage roles |
| !setup list [number=1] · /setup list | List pending requests for review. | manage roles |
| !setup reqrole [role] · /setup reqrole | Set or clear the prerequisite role for all requests. | manage roles |
| !setup reset · /setup reset | Clear role mappings and cancel pending requests. | manage roles |
| !setup review &lt;request_id&gt; &lt;approve&gt; · /setup review | Approve or reject a pending role request. | manage roles |
| !setup staff &lt;role&gt; [automatic=False] · /setup staff | Configure the staff role and approval policy. | manage roles |
| !setup vip &lt;role&gt; [automatic=False] · /setup vip | Configure the vip role and approval policy. | manage roles |
| !staff · /staff | Request the configured staff role. | server member |
| !testbirthday · /testbirthday | Preview the configured birthday announcement here. | manage guild |
| !vip · /vip | Request the configured vip role. | server member |

## Confessions

| Prefix syntax and slash path | Action | Required member permission |
| --- | --- | --- |
| !confess · /confess | Open a private form. Never type the confession into a prefix message. | server member |
| !confession · choose a slash subcommand | Configure public-facing anonymous submissions and private review. | server member |
| !confession panel &lt;channel&gt; · /confession panel | Post a persistent private-submission button. | manage guild |
| !confession reset · /confession reset | Disable confessions and discard pending submission records. | manage guild |
| !confession setup &lt;channel&gt; &lt;review&gt; [approval=True] [color=7295EC] · /confession setup | Set publishing and private moderation channels, approval mode and color. | manage guild |

## Events

| Prefix syntax and slash path | Action | Required member permission |
| --- | --- | --- |
| !autoresponder · /autoresponder info | Configure trigger phrases and responses. | manage guild |
| !autoresponder add &lt;name&gt; &lt;trigger&gt; &lt;response&gt; [partial=False] [case=False] [channel] [role] [embed=True] [cooldown=15] · /autoresponder add | Create a trigger and configure its matching and output. | manage guild |
| !autoresponder edit &lt;name&gt; &lt;trigger&gt; &lt;response&gt; [partial=False] [case=False] [channel] [role] [embed=True] [cooldown=15] · /autoresponder edit | Replace a trigger's matching and output settings. | manage guild |
| !autoresponder remove &lt;name&gt; · /autoresponder remove | Remove an autoresponder. | manage guild |
| !autoresponder show [number=1] · /autoresponder show | List trigger phrases and their enabled state. | manage guild |
| !autoresponder toggle &lt;name&gt; &lt;enabled&gt; · /autoresponder toggle | Enable or pause one trigger. | manage guild |
| !logger · /logger info | Show configured event log destinations. | manage guild |
| !logger disable &lt;category&gt; · /logger disable | Disable a category or all event logging. | manage guild |
| !logger repair [replacement] · /logger repair | Diagnose broken log destinations and optionally reroute them. | manage guild |
| !logger setup &lt;category&gt; &lt;channel&gt; · /logger setup | Route one event category or all categories to a channel. | manage guild |

## Fun

| Prefix syntax and slash path | Action | Required member permission |
| --- | --- | --- |
| !8ball [question] · /fun 8ball | Get a playful 8ball response. | server member |
| !bite [member] · /emote bite | Share a cartoon bite reaction. | server member |
| !blush [member] · /reaction blush | Share a cartoon blush reaction. | server member |
| !bonk [member] · /emote bonk | Share a cartoon bonk reaction. | server member |
| !bored [member] · /emote bored | Share a cartoon bored reaction. | server member |
| !bow [member] · /reaction bow | Share a cartoon bow reaction. | server member |
| !clap [member] · /reaction clap | Share a cartoon clap reaction. | server member |
| !compliment [question] · /fun compliment | Get a playful compliment response. | server member |
| !cry [member] · /reaction cry | Share a cartoon cry reaction. | server member |
| !cuddle [member] · /reaction cuddle | Share a cartoon cuddle reaction. | server member |
| !cute [question] · /fun cute | Get a playful cute response. | server member |
| !dance [member] · /reaction dance | Share a cartoon dance reaction. | server member |
| !dare [question] · /fun dare | Get a playful dare response. | server member |
| !drink [member] · /emote drink | Share a cartoon drink reaction. | server member |
| !eat [member] · /emote eat | Share a cartoon eat reaction. | server member |
| !emote · choose a slash subcommand | More cartoon expressions and gestures. | server member |
| !emote bite [member] · /emote bite | Share a cartoon bite reaction. | server member |
| !emote bonk [member] · /emote bonk | Share a cartoon bonk reaction. | server member |
| !emote bored [member] · /emote bored | Share a cartoon bored reaction. | server member |
| !emote drink [member] · /emote drink | Share a cartoon drink reaction. | server member |
| !emote eat [member] · /emote eat | Share a cartoon eat reaction. | server member |
| !emote handhold [member] · /emote handhold | Share a cartoon handhold reaction. | server member |
| !emote highfive [member] · /emote highfive | Share a cartoon highfive reaction. | server member |
| !emote kill [member] · /emote kill | Share a cartoon kill reaction. | server member |
| !emote pout [member] · /emote pout | Share a cartoon pout reaction. | server member |
| !emote punch [member] · /emote punch | Share a cartoon punch reaction. | server member |
| !emote run [member] · /emote run | Share a cartoon run reaction. | server member |
| !emote shoot [member] · /emote shoot | Share a cartoon shoot reaction. | server member |
| !emote sleep [member] · /emote sleep | Share a cartoon sleep reaction. | server member |
| !emote stare [member] · /emote stare | Share a cartoon stare reaction. | server member |
| !facepalm [member] · /reaction facepalm | Share a cartoon facepalm reaction. | server member |
| !fakeban [question] · /fun fakeban | Get a playful fakeban response. | server member |
| !fun · choose a slash subcommand | Games, jokes and optional online providers. | server member |
| !fun 8ball [question] · /fun 8ball | Get a playful 8ball response. | server member |
| !fun compliment [question] · /fun compliment | Get a playful compliment response. | server member |
| !fun cute [question] · /fun cute | Get a playful cute response. | server member |
| !fun dare [question] · /fun dare | Get a playful dare response. | server member |
| !fun fakeban [question] · /fun fakeban | Get a playful fakeban response. | server member |
| !fun hack [question] · /fun hack | Get a playful hack response. | server member |
| !fun horny [question] · /fun horny | Get a playful horny response. | server member |
| !fun howgay [question] · /fun howgay | Get a playful howgay response. | server member |
| !fun intelligence [question] · /fun intelligence | Get a playful intelligence response. | server member |
| !fun iplookup [question] · /fun iplookup | Get a playful iplookup response. | server member |
| !fun lesbian [question] · /fun lesbian | Get a playful lesbian response. | server member |
| !fun ship [question] · /fun ship | Get a playful ship response. | server member |
| !fun spank [question] · /fun spank | Get a playful spank response. | server member |
| !fun token [question] · /fun token | Get a playful token response. | server member |
| !fun truth [question] · /fun truth | Get a playful truth response. | server member |
| !fun wizz [question] · /fun wizz | Get a playful wizz response. | server member |
| !gif &lt;query&gt; · /gif | Search G-rated GIFs with the configured GIPHY key. | server member |
| !hack [question] · /fun hack | Get a playful hack response. | server member |
| !handhold [member] · /emote handhold | Share a cartoon handhold reaction. | server member |
| !highfive [member] · /emote highfive | Share a cartoon highfive reaction. | server member |
| !horny [question] · /fun horny | Get a playful horny response. | server member |
| !howgay [question] · /fun howgay | Get a playful howgay response. | server member |
| !hug [member] · /reaction hug | Share a cartoon hug reaction. | server member |
| !image &lt;query&gt; · /image | Search for a G-rated sticker image. | server member |
| !intelligence [question] · /fun intelligence | Get a playful intelligence response. | server member |
| !iplookup [question] · /fun iplookup | Get a playful iplookup response. | server member |
| !kill [member] · /emote kill | Share a cartoon kill reaction. | server member |
| !kiss [member] · /reaction kiss | Share a cartoon kiss reaction. | server member |
| !laugh [member] · /reaction laugh | Share a cartoon laugh reaction. | server member |
| !lesbian [question] · /fun lesbian | Get a playful lesbian response. | server member |
| !pat [member] · /reaction pat | Share a cartoon pat reaction. | server member |
| !poke [member] · /reaction poke | Share a cartoon poke reaction. | server member |
| !pout [member] · /emote pout | Share a cartoon pout reaction. | server member |
| !punch [member] · /emote punch | Share a cartoon punch reaction. | server member |
| !reaction · choose a slash subcommand | Send a friendly cartoon reaction. | server member |
| !reaction blush [member] · /reaction blush | Share a cartoon blush reaction. | server member |
| !reaction bow [member] · /reaction bow | Share a cartoon bow reaction. | server member |
| !reaction clap [member] · /reaction clap | Share a cartoon clap reaction. | server member |
| !reaction cry [member] · /reaction cry | Share a cartoon cry reaction. | server member |
| !reaction cuddle [member] · /reaction cuddle | Share a cartoon cuddle reaction. | server member |
| !reaction dance [member] · /reaction dance | Share a cartoon dance reaction. | server member |
| !reaction facepalm [member] · /reaction facepalm | Share a cartoon facepalm reaction. | server member |
| !reaction hug [member] · /reaction hug | Share a cartoon hug reaction. | server member |
| !reaction kiss [member] · /reaction kiss | Share a cartoon kiss reaction. | server member |
| !reaction laugh [member] · /reaction laugh | Share a cartoon laugh reaction. | server member |
| !reaction pat [member] · /reaction pat | Share a cartoon pat reaction. | server member |
| !reaction poke [member] · /reaction poke | Share a cartoon poke reaction. | server member |
| !reaction salute [member] · /reaction salute | Share a cartoon salute reaction. | server member |
| !reaction shrug [member] · /reaction shrug | Share a cartoon shrug reaction. | server member |
| !reaction slap [member] · /reaction slap | Share a cartoon slap reaction. | server member |
| !reaction smile [member] · /reaction smile | Share a cartoon smile reaction. | server member |
| !reaction thumbsup [member] · /reaction thumbsup | Share a cartoon thumbsup reaction. | server member |
| !reaction tickle [member] · /reaction tickle | Share a cartoon tickle reaction. | server member |
| !reaction wave [member] · /reaction wave | Share a cartoon wave reaction. | server member |
| !reaction wink [member] · /reaction wink | Share a cartoon wink reaction. | server member |
| !run [member] · /emote run | Share a cartoon run reaction. | server member |
| !salute [member] · /reaction salute | Share a cartoon salute reaction. | server member |
| !ship [question] · /fun ship | Get a playful ship response. | server member |
| !shoot [member] · /emote shoot | Share a cartoon shoot reaction. | server member |
| !shrug [member] · /reaction shrug | Share a cartoon shrug reaction. | server member |
| !slap [member] · /reaction slap | Share a cartoon slap reaction. | server member |
| !sleep [member] · /emote sleep | Share a cartoon sleep reaction. | server member |
| !smile [member] · /reaction smile | Share a cartoon smile reaction. | server member |
| !spank [question] · /fun spank | Get a playful spank response. | server member |
| !stare [member] · /emote stare | Share a cartoon stare reaction. | server member |
| !thumbsup [member] · /reaction thumbsup | Share a cartoon thumbsup reaction. | server member |
| !tickle [member] · /reaction tickle | Share a cartoon tickle reaction. | server member |
| !token [question] · /fun token | Get a playful token response. | server member |
| !translate &lt;language&gt; &lt;text&gt; · /translate | Translate text using the configured LibreTranslate HTTPS endpoint. | server member |
| !truth [question] · /fun truth | Get a playful truth response. | server member |
| !wave [member] · /reaction wave | Share a cartoon wave reaction. | server member |
| !weather &lt;city&gt; · /weather | Look up current temperature and wind by city name. | server member |
| !wink [member] · /reaction wink | Share a cartoon wink reaction. | server member |
| !wizz [question] · /fun wizz | Get a playful wizz response. | server member |

## Games

| Prefix syntax and slash path | Action | Required member permission |
| --- | --- | --- |
| !gend &lt;message_id&gt; · /gend | End a giveaway by its message ID. | manage guild |
| !greroll &lt;message_id&gt; · /greroll | Draw new winners from remaining eligible entrants. | manage guild |
| !gstart [minutes=60] [winners=1] [channel] [prize] [role] [title=Giveaway] · /gstart | Start a timed prize draw with an optional eligibility role. | manage guild |
| !gtn · /gtn about | Guess the number by posting an integer in the game channel. | server member |
| !gtn hint · /gtn hint | Consume one hint and narrow the range. | server member |
| !gtn leaderboard [number=1] · /gtn leaderboard | List number-game wins. | server member |
| !gtn start [low=1] [high=100] [hints=3] · /gtn start | Start a number game in this channel. | manage messages |
| !gtn status · /gtn status | Show the current range and hints remaining. | server member |
| !gtn stop · /gtn stop | Stop this channel's game. | manage messages |

## Guide

| Prefix syntax and slash path | Action | Required member permission |
| --- | --- | --- |
| !help [query] [number=1] · /help | Search visible commands by name or category and page through usage. | server member |

## Utility

| Prefix syntax and slash path | Action | Required member permission |
| --- | --- | --- |
| !counting · choose a slash subcommand | Play sequential counting in a configured channel. | server member |
| !counting achievements · /counting achievements | Show earned contribution milestones. | server member |
| !counting channel &lt;channel&gt; · /counting channel | Choose the counting channel. | manage guild |
| !counting config [reset_on_error=False] [milestone=100] [reward] · /counting config | Set wrong-number handling and milestone celebrations. | manage guild |
| !counting disable · /counting disable | Pause counting without losing progress. | manage guild |
| !counting enable · /counting enable | Enable counting in the selected channel. | manage guild |
| !counting global [number=1] · /counting global | Rank global contributions without publishing member identities. | server member |
| !counting info · /counting info | Show active counting settings. | server member |
| !counting leaderboard [number=1] · /counting leaderboard | Show this server's top counters. | server member |
| !counting reset · /counting reset | Reset the current streak and retain lifetime scores. | manage guild |
| !counting stats · /counting stats | Show the current and best streak. | server member |
| !ignore · choose a slash subcommand | Manage command, channel, user and bypass rules. | administrator |
| !ignore bypass · choose a slash subcommand | Manage bypass rules. | server member |
| !ignore bypass add &lt;target&gt; · /ignore bypass add | Add a bypass rule. | administrator |
| !ignore bypass remove &lt;target&gt; · /ignore bypass remove | Remove a bypass rule. | administrator |
| !ignore bypass show [number=1] · /ignore bypass show | Show stored ignore rules for this category. | administrator |
| !ignore channel · choose a slash subcommand | Manage channel rules. | server member |
| !ignore channel add &lt;target&gt; · /ignore channel add | Add a channel rule. | administrator |
| !ignore channel remove &lt;target&gt; · /ignore channel remove | Remove a channel rule. | administrator |
| !ignore channel show [number=1] · /ignore channel show | Show stored ignore rules for this category. | administrator |
| !ignore command · choose a slash subcommand | Manage command rules. | server member |
| !ignore command add &lt;target&gt; · /ignore command add | Add a command rule. | administrator |
| !ignore command remove &lt;target&gt; · /ignore command remove | Remove a command rule. | administrator |
| !ignore command show [number=1] · /ignore command show | Show stored ignore rules for this category. | administrator |
| !ignore user · choose a slash subcommand | Manage user rules. | server member |
| !ignore user add &lt;target&gt; · /ignore user add | Add a user rule. | administrator |
| !ignore user remove &lt;target&gt; · /ignore user remove | Remove a user rule. | administrator |
| !ignore user show [number=1] · /ignore user show | Show stored ignore rules for this category. | administrator |
| !todo · choose a slash subcommand | Manage your personal task list privately. | server member |
| !todo add &lt;task&gt; · /todo add | Add a personal task. Use slash input for privacy. | server member |
| !todo clear · /todo clear | Clear your personal task list after confirmation. | server member |
| !todo list [number=1] · /todo list | List your tasks by page. | server member |
| !todo remove &lt;ident&gt; · /todo remove | Finish and remove one of your tasks. | server member |
| !unvoid &lt;ident&gt; · /unvoid | Post a bot-authored text copy in its original channel. | manage messages |
| !void &lt;message_id&gt; · /void | Archive a text copy and confirm deletion of the original. | manage messages |
| !voidhistory [number=1] · /voidhistory | List archive item IDs for the current source channel. | manage messages |
| !voidsetup &lt;channel&gt; · /voidsetup | Choose a private staff archive channel. | manage guild |

## Voice

| Prefix syntax and slash path | Action | Required member permission |
| --- | --- | --- |
| !vcdeafen &lt;member&gt; · /vcdeafen | Apply vcdeafen to one connected member. | deafen members |
| !vcdeafenall &lt;source&gt; · /vcdeafenall | Apply vcdeafenall to eligible channel members after confirmation. | deafen members |
| !vckick &lt;member&gt; · /vckick | Apply vckick to one connected member. | move members |
| !vckickall &lt;source&gt; · /vckickall | Apply vckickall to eligible channel members after confirmation. | move members |
| !vclock &lt;channel&gt; · /vclock | Change or restore connect on a voice channel. | manage roles |
| !vcmove &lt;member&gt; &lt;destination&gt; · /vcmove | Apply vcmove to one connected member. | move members |
| !vcmoveall &lt;source&gt; &lt;destination&gt; · /vcmoveall | Apply vcmoveall to eligible channel members after confirmation. | move members |
| !vcmute &lt;member&gt; · /vcmute | Apply vcmute to one connected member. | mute members |
| !vcmuteall &lt;source&gt; · /vcmuteall | Apply vcmuteall to eligible channel members after confirmation. | mute members |
| !vcprivate &lt;channel&gt; · /vcprivate | Change or restore view_channel on a voice channel. | manage roles |
| !vcpull &lt;member&gt; · /vcpull | Apply vcpull to one connected member. | move members |
| !vcpullall &lt;source&gt; · /vcpullall | Apply vcpullall to eligible channel members after confirmation. | move members |
| !vcrole · /vcrole show | Show the default voice role access mode. | manage roles |
| !vcrole add &lt;channel&gt; &lt;role&gt; · /vcrole add | Grant configured voice access to a role. | manage roles |
| !vcrole config &lt;mode&gt; · /vcrole config | Set default grants to connect or view_connect. | manage roles |
| !vcrole remove &lt;channel&gt; &lt;role&gt; · /vcrole remove | Clear a role's explicit connect and view permissions. | manage roles |
| !vcundeafall &lt;source&gt; · /vcundeafall | Apply vcundeafall to eligible channel members after confirmation. | deafen members |
| !vcundeafen &lt;member&gt; · /vcundeafen | Apply vcundeafen to one connected member. | deafen members |
| !vcunlock &lt;channel&gt; · /vcunlock | Change or restore connect on a voice channel. | manage roles |
| !vcunmute &lt;member&gt; · /vcunmute | Apply vcunmute to one connected member. | mute members |
| !vcunmuteall &lt;source&gt; · /vcunmuteall | Apply vcunmuteall to eligible channel members after confirmation. | mute members |
| !vcunprivate &lt;channel&gt; · /vcunprivate | Change or restore view_channel on a voice channel. | manage roles |
