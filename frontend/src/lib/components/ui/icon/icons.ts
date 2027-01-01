// Only icons the app uses. Add an import + entry here, never import @lucide/svelte elsewhere.
import BookOpen from '@lucide/svelte/icons/book-open';
import ChevronDown from '@lucide/svelte/icons/chevron-down';
import Check from '@lucide/svelte/icons/check';
import ChefHat from '@lucide/svelte/icons/chef-hat';
import Clock from '@lucide/svelte/icons/clock';
import Copy from '@lucide/svelte/icons/copy';
import FileText from '@lucide/svelte/icons/file-text';
import Heart from '@lucide/svelte/icons/heart';
import KeyRound from '@lucide/svelte/icons/key-round';
import Link from '@lucide/svelte/icons/link';
import LogOut from '@lucide/svelte/icons/log-out';
import Plus from '@lucide/svelte/icons/plus';
import Search from '@lucide/svelte/icons/search';
import Share2 from '@lucide/svelte/icons/share-2';
import ShoppingBasket from '@lucide/svelte/icons/shopping-basket';
import Timer from '@lucide/svelte/icons/timer';
import TriangleAlert from '@lucide/svelte/icons/triangle-alert';
import Users from '@lucide/svelte/icons/users';
import X from '@lucide/svelte/icons/x';
import ArrowLeft from '@lucide/svelte/icons/arrow-left';
import ChevronLeft from '@lucide/svelte/icons/chevron-left';
import ChevronRight from '@lucide/svelte/icons/chevron-right';
import Download from '@lucide/svelte/icons/download';
import ExternalLink from '@lucide/svelte/icons/external-link';
import GripVertical from '@lucide/svelte/icons/grip-vertical';
import ImagePlus from '@lucide/svelte/icons/image-plus';
import LayoutGrid from '@lucide/svelte/icons/layout-grid';
import List from '@lucide/svelte/icons/list';
import Minus from '@lucide/svelte/icons/minus';
import Pencil from '@lucide/svelte/icons/pencil';
import Pause from '@lucide/svelte/icons/pause';
import Square from '@lucide/svelte/icons/square';
import Play from '@lucide/svelte/icons/play';
import RotateCcw from '@lucide/svelte/icons/rotate-ccw';
import Sun from '@lucide/svelte/icons/sun';
import Trash from '@lucide/svelte/icons/trash';
import Globe from '@lucide/svelte/icons/globe';
import Lock from '@lucide/svelte/icons/lock';
import Bell from '@lucide/svelte/icons/bell';
import Share from '@lucide/svelte/icons/share';
import Ellipsis from '@lucide/svelte/icons/ellipsis';
import History from '@lucide/svelte/icons/history';
import SortDesc from '@lucide/svelte/icons/arrow-down-wide-narrow';
import SortAsc from '@lucide/svelte/icons/arrow-up-narrow-wide';
import Settings from '@lucide/svelte/icons/settings';
import Carrot from '@lucide/svelte/icons/carrot';
import Smartphone from '@lucide/svelte/icons/smartphone';
import Plug from '@lucide/svelte/icons/plug';
import UserPlus from '@lucide/svelte/icons/user-plus';
export const icons = {
  settings: Settings,
  carrot: Carrot,
  smartphone: Smartphone,
  plug: Plug,
  'user-plus': UserPlus,
  pause: Pause,
  stop: Square,
  share: Share,
  'sort-desc': SortDesc,
  'sort-asc': SortAsc,
  more: Ellipsis,
  history: History,
  'chevron-down': ChevronDown,
  bell: Bell,
  globe: Globe,
  lock: Lock,
  trash: Trash,
  sun: Sun,
  'rotate-ccw': RotateCcw,
  play: Play,
  pencil: Pencil,
  minus: Minus,
  list: List,
  'layout-grid': LayoutGrid,
  'image-plus': ImagePlus,
  'grip-vertical': GripVertical,
  'external-link': ExternalLink,
  download: Download,
  'chevron-right': ChevronRight,
  'chevron-left': ChevronLeft,
  'arrow-left': ArrowLeft,
  'book-open': BookOpen,
  check: Check,
  'chef-hat': ChefHat,
  clock: Clock,
  copy: Copy,
  heart: Heart,
  'file-text': FileText,
  'key-round': KeyRound,
  link: Link,
  'log-out': LogOut,
  plus: Plus,
  search: Search,
  'share-2': Share2,
  'shopping-basket': ShoppingBasket,
  timer: Timer,
  'triangle-alert': TriangleAlert,
  users: Users,
  x: X
};

export type IconName = keyof typeof icons;
