# Only replace the stock local prompt. Leave SSH, custom prompts and plain terminals alone.
if [[ -o interactive && $PROMPT == '%m%# ' && $TERM != dumb && $TERM != linux &&
      -z ${SSH_CONNECTION-} && -z ${NO_COLOR-} && $EUID != 0 ]]; then
  # Zsh expands the path and last exit code itself. No hook or subprocess per command.
  PROMPT='%F{#add7c7}%3~%f %(?.%F{#8d9da8}›.%F{#d99b9b}%? ›)%f '
  if [[ $TERM == xterm-kitty && -n ${KITTY_WINDOW_ID-} ]]; then
    PROMPT='%F{2}%3~%f %(?.%F{8}›.%F{1}%? ›)%f '
  fi
fi
