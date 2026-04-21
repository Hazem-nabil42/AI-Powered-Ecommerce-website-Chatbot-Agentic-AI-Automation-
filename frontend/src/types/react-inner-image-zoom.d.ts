declare module 'react-inner-image-zoom' {
  import React from 'react';

  interface InnerImageZoomProps {
    src: string;
    zoomSrc?: string;
    alt?: string;
    fadeDuration?: number;
    zoomType?: 'click' | 'hover';
    zoomPreload?: boolean;
    zoomScale?: number;
    className?: string;
    hasSpacer?: boolean;
    hideCloseButton?: boolean;
    hideHint?: boolean;
    moveType?: 'pan' | 'drag';
  }

  const InnerImageZoom: React.FC<InnerImageZoomProps>;
  export default InnerImageZoom;
}
