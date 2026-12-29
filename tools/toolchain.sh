# Source after setting BOUGH_ROOT to the checkout.
HORIZON_ROOT="$BOUGH_ROOT/.bough-deps/horizon"
export HORIZON_ROOT
read -r revision < "$BOUGH_ROOT/horizon.rev"
if [ "$(git -C "$HORIZON_ROOT" rev-parse HEAD 2>/dev/null)" != "$revision" ] ||
    ! cmp -s "$BOUGH_ROOT/wolf-toolchain.toml" "$HORIZON_ROOT/wolf-toolchain.toml"; then
    printf '%s\n' 'The pinned Horizon checkout is missing or different. Run tools/fetch-deps.' >&2
    exit 1
fi
unset WOLF_BIN LUPIN_BIN WOLF_STD
. "$HORIZON_ROOT/tools/lib-toolchain.sh"
