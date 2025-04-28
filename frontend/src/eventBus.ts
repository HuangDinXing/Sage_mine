import mitt from 'mitt';

type ApplicationEvents = {
  'conversation-created': string;
};

const emitter = mitt<ApplicationEvents>();

export default emitter;
